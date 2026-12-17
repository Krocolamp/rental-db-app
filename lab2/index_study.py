"""Дослідження ефективності індексів B-tree та GIN (варіант 12).

Скрипт виконує однаковий набір запитів двічі — без індексів і з
індексами — за допомогою EXPLAIN (ANALYZE, BUFFERS), повторюючи кожне
вимірювання кілька разів і беручи найкращий результат (щоб зменшити
вплив холодного кешу). Результати зводяться у таблицю і зберігаються
разом із повними планами виконання у файл logs/index_study.txt.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from model import db  # noqa: E402
from lab2.sqlutil import split_sql  # noqa: E402

REPEATS = 3

QUERIES = [
    ("Q1", "Фільтрація за вузьким діапазоном дат (тиждень)",
     """SELECT count(*) AS rentals, sum(total_cost) AS revenue
          FROM rental
         WHERE rent_date BETWEEN DATE '2024-03-01' AND DATE '2024-03-07'"""),

    ("Q2", "Сортування за датою з обмеженням вибірки",
     """SELECT rental_id, client_id, rent_date, total_cost
          FROM rental
         ORDER BY rent_date DESC
         LIMIT 20"""),

    ("Q3", "Групування та агрегування у діапазоні трьох місяців",
     """SELECT date_trunc('month', rent_date) AS month,
               count(*)                       AS rentals,
               round(avg(total_cost), 2)      AS avg_cost,
               sum(total_cost)                AS revenue
          FROM rental
         WHERE rent_date BETWEEN DATE '2024-01-01' AND DATE '2024-03-31'
         GROUP BY month
         ORDER BY month"""),

    ("Q4", "Повнотекстовий пошук моделі спорядження (GIN)",
     """SELECT equipment_id, model, serial_number, price_per_day
          FROM equipment
         WHERE to_tsvector('simple', model) @@ to_tsquery('simple', 'Trek')
         ORDER BY price_per_day DESC
         LIMIT 20"""),

    ("Q5", "Повнотекстовий пошук за двома лексемами (GIN)",
     """SELECT count(*) AS found
          FROM equipment
         WHERE to_tsvector('simple', model)
               @@ to_tsquery('simple', 'Trek & Tour')"""),

    ("Q6", "Випадок без виграшу: вибірка майже всієї таблиці",
     """SELECT count(*) AS rentals
          FROM rental
         WHERE rent_date >= DATE '2024-01-01'"""),

    ("Q7", "Випадок без виграшу: пошук підрядка через ILIKE",
     """SELECT count(*) AS found
          FROM equipment
         WHERE model ILIKE '%Tour%'"""),
]


def explain(sql: str) -> tuple[float, str]:
    """Повернути (час виконання в мс, повний план) за EXPLAIN ANALYZE."""
    plan = db.explain(sql)
    ms = 0.0
    for line in plan.splitlines():
        if "Execution Time" in line:
            ms = float(line.split(":")[1].strip().split(" ")[0])
    return ms, plan


def measure(sql: str) -> tuple[float, str]:
    best, best_plan = None, ""
    for _ in range(REPEATS):
        ms, plan = explain(sql)
        if best is None or ms < best:
            best, best_plan = ms, plan
    return best, best_plan


def scan_kind(plan: str) -> str:
    for marker in ("Bitmap Index Scan", "Index Only Scan", "Index Scan",
                   "Seq Scan"):
        if marker in plan:
            return marker
    return "—"


def run_script(path: Path) -> None:
    for st in split_sql(path.read_text(encoding="utf-8")):
        db.execute(st)


def main() -> int:
    out_lines: list[str] = []

    def emit(text: str = "") -> None:
        print(text)
        out_lines.append(text)

    emit("Дослідження індексів B-tree і GIN (варіант 12)")
    emit(f"Сервер: {db.server_version().split(',')[0]}")
    rows = db.fetch_all(
        "SELECT relname, n_live_tup FROM pg_stat_user_tables "
        "WHERE relname IN ('rental','equipment') ORDER BY relname")
    emit("Обсяг тестових даних: " +
         ", ".join(f"{r['relname']} — {r['n_live_tup']} рядків" for r in rows))
    emit(f"Кожне вимірювання повторено {REPEATS} рази, узято найкращий час.")
    emit()

    emit(">>> Етап 1. Вимірювання БЕЗ індексів")
    run_script(ROOT / "lab2" / "sql" / "11_drop_indexes.sql")
    before = {}
    for key, title, sql in QUERIES:
        ms, plan = measure(sql)
        before[key] = (ms, plan)
        emit(f"  {key}  {ms:9.2f} мс   {scan_kind(plan):<18} {title}")

    emit()
    emit(">>> Етап 2. Створення індексів")
    run_script(ROOT / "lab2" / "sql" / "10_indexes.sql")
    idx = db.fetch_all(
        "SELECT indexrelname, pg_size_pretty(pg_relation_size(indexrelid)) AS sz "
        "FROM pg_stat_user_indexes WHERE indexrelname IN "
        "('idx_rental_rent_date','idx_equipment_model_fts') "
        "ORDER BY indexrelname")
    for r in idx:
        emit(f"  {r['indexrelname']:<28} розмір {r['sz']}")

    emit()
    emit(">>> Етап 3. Вимірювання З індексами")
    after = {}
    for key, title, sql in QUERIES:
        ms, plan = measure(sql)
        after[key] = (ms, plan)
        emit(f"  {key}  {ms:9.2f} мс   {scan_kind(plan):<18} {title}")

    emit()
    emit(">>> Підсумкове порівняння")
    emit(f"  {'Запит':<5} {'До, мс':>10} {'Після, мс':>11} {'Прискорення':>13}"
         f"  {'Метод доступу після':<20}")
    emit("  " + "-" * 74)
    for key, title, _ in QUERIES:
        b, a = before[key][0], after[key][0]
        ratio = (b / a) if a else 0
        emit(f"  {key:<5} {b:>10.2f} {a:>11.2f} {ratio:>12.1f}x"
             f"  {scan_kind(after[key][1]):<20}")

    emit()
    emit("=" * 78)
    emit("ПОВНІ ПЛАНИ ВИКОНАННЯ")
    emit("=" * 78)
    for key, title, sql in QUERIES:
        emit()
        emit(f"--- {key}. {title} ---")
        emit("SQL:")
        for line in sql.strip().splitlines():
            emit("    " + line.strip())
        emit()
        emit("  План БЕЗ індексів:")
        for line in before[key][1].splitlines():
            emit("    " + line)
        emit()
        emit("  План З індексами:")
        for line in after[key][1].splitlines():
            emit("    " + line)

    log = ROOT / "logs" / "index_study.txt"
    log.parent.mkdir(exist_ok=True)
    log.write_text("\n".join(out_lines), encoding="utf-8")
    print(f"\nПротокол збережено: {log}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
