"""Перевірка роботи тригера AFTER INSERT / UPDATE (варіант 12).

Чотири сценарії:
  1. INSERT незакритої оренди  — спорядження стає недоступним;
  2. UPDATE із закриттям оренди — спорядження повертається в обіг;
  3. UPDATE зі зміною одиниці спорядження — перемикання двох рядків;
  4. INSERT із перевищенням кредитного ліміту — спрацювання блоку
     EXCEPTION: операція не скасовується, у протокол пишеться WARN.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from model import db  # noqa: E402
from lab2.sqlutil import split_sql  # noqa: E402

OUT: list[str] = []


def emit(text: str = "") -> None:
    print(text)
    OUT.append(text)


def show(title: str, sql: str, params=None) -> None:
    rows = db.fetch_all(sql, params)
    emit(f"  {title}")
    if not rows:
        emit("    (порожньо)")
        return
    cols = list(rows[0].keys())
    emit("    " + " | ".join(f"{c}" for c in cols))
    for r in rows:
        emit("    " + " | ".join(str(r[c]) for c in cols))


def run_script(path: Path) -> None:
    for st in split_sql(path.read_text(encoding="utf-8")):
        db.execute(st)


def setup() -> tuple[int, int, int]:
    """Підготувати ізольовані дані для демонстрації."""
    db.execute("DELETE FROM rental_audit")
    db.execute("DELETE FROM client_stat WHERE client_id IN "
               "(SELECT client_id FROM client WHERE phone LIKE 'DEMO%')")
    db.execute("DELETE FROM rental WHERE client_id IN "
               "(SELECT client_id FROM client WHERE phone LIKE 'DEMO%')")
    db.execute("DELETE FROM client WHERE phone LIKE 'DEMO%'")
    db.execute("DELETE FROM equipment WHERE serial_number LIKE 'DEMO%'")
    db.execute("DELETE FROM category WHERE name LIKE 'DEMO%'")

    cat = db.fetch_one(
        "INSERT INTO category (name, deposit_amount) "
        "VALUES ('DEMO Демонстраційна категорія', 1000) RETURNING category_id")
    e1 = db.fetch_one(
        "INSERT INTO equipment (category_id, model, serial_number, "
        "price_per_day, is_available) VALUES (%s, 'DEMO Лижі Alpha', "
        "'DEMO-0001', 500, TRUE) RETURNING equipment_id", (cat["category_id"],))
    e2 = db.fetch_one(
        "INSERT INTO equipment (category_id, model, serial_number, "
        "price_per_day, is_available) VALUES (%s, 'DEMO Лижі Beta', "
        "'DEMO-0002', 700, TRUE) RETURNING equipment_id", (cat["category_id"],))
    cli = db.fetch_one(
        "INSERT INTO client (last_name, first_name, phone, email) "
        "VALUES ('Демонстраційний', 'Клієнт', 'DEMO-0001', NULL) "
        "RETURNING client_id")
    return cli["client_id"], e1["equipment_id"], e2["equipment_id"]


def main() -> int:
    emit("Перевірка тригера trg_rental_after_iu (AFTER INSERT OR UPDATE)")
    emit(f"Сервер: {db.server_version().split(',')[0]}")
    emit()

    run_script(ROOT / "lab2" / "sql" / "20_trigger.sql")
    emit("Тригерну функцію та тригер створено.")
    emit()

    client_id, eq1, eq2 = setup()
    emit(f"Підготовлено дані: клієнт #{client_id}, "
         f"спорядження #{eq1} та #{eq2}.")
    emit()

    EQ = ("SELECT equipment_id, model, is_available FROM equipment "
          "WHERE equipment_id IN (%s, %s) ORDER BY equipment_id")
    ST = ("SELECT client_id, rentals_count, open_count, total_spent, "
          "last_rent_date FROM client_stat WHERE client_id = %s")
    AU = ("SELECT audit_id, rental_id, operation, severity, note "
          "FROM rental_audit ORDER BY audit_id")

    # ---------------- Сценарій 1 ----------------
    emit("=" * 78)
    emit("СЦЕНАРІЙ 1. INSERT незакритої оренди (подія INSERT)")
    emit("=" * 78)
    show("Початковий стан спорядження:", EQ, (eq1, eq2))
    emit()
    emit("  SQL: INSERT INTO rental (client_id, equipment_id, rent_date) "
         f"VALUES ({client_id}, {eq1}, DATE '2026-11-01');")
    r1 = db.fetch_one(
        "INSERT INTO rental (client_id, equipment_id, rent_date) "
        "VALUES (%s, %s, DATE '2026-11-01') RETURNING rental_id",
        (client_id, eq1))
    emit(f"  Створено оренду #{r1['rental_id']}.")
    emit()
    show("Стан спорядження після спрацювання тригера:", EQ, (eq1, eq2))
    emit()
    show("Зведені показники клієнта:", ST, (client_id,))
    emit()
    emit("  Пояснення: гілка IF для TG_OP = 'INSERT' виявила, що "
         "return_date IS NULL,")
    emit("  тому одиницю #%d позначено як недоступну. Курсорний цикл "
         "перерахував" % eq1)
    emit("  показники клієнта, рядок client_stat створено.")
    emit()

    # ---------------- Сценарій 2 ----------------
    emit("=" * 78)
    emit("СЦЕНАРІЙ 2. UPDATE із закриттям оренди (подія UPDATE)")
    emit("=" * 78)
    emit("  SQL: UPDATE rental SET return_date = DATE '2026-11-05', "
         f"total_cost = 2500 WHERE rental_id = {r1['rental_id']};")
    db.execute("UPDATE rental SET return_date = DATE '2026-11-05', "
               "total_cost = 2500 WHERE rental_id = %s", (r1["rental_id"],))
    emit()
    show("Стан спорядження:", EQ, (eq1, eq2))
    emit()
    show("Зведені показники клієнта:", ST, (client_id,))
    emit()
    emit("  Пояснення: гілка CASE виявила перехід return_date з NULL у "
         "значення,")
    emit("  тому спорядження повернено до обігу. Лічильник open_count "
         "зменшився до 0,")
    emit("  сума витрат оновилася до 2500.00.")
    emit()

    # ---------------- Сценарій 3 ----------------
    emit("=" * 78)
    emit("СЦЕНАРІЙ 3. UPDATE зі зміною одиниці спорядження (подія UPDATE)")
    emit("=" * 78)
    r2 = db.fetch_one(
        "INSERT INTO rental (client_id, equipment_id, rent_date) "
        "VALUES (%s, %s, DATE '2026-11-10') RETURNING rental_id",
        (client_id, eq1))
    emit(f"  Оформлено ще одну відкриту оренду #{r2['rental_id']} "
         f"на одиницю #{eq1}.")
    show("Стан спорядження:", EQ, (eq1, eq2))
    emit()
    emit(f"  SQL: UPDATE rental SET equipment_id = {eq2} "
         f"WHERE rental_id = {r2['rental_id']};")
    db.execute("UPDATE rental SET equipment_id = %s WHERE rental_id = %s",
               (eq2, r2["rental_id"]))
    emit()
    show("Стан спорядження після заміни:", EQ, (eq1, eq2))
    emit()
    emit("  Пояснення: спрацювала гілка CASE для OLD.equipment_id <> "
         "NEW.equipment_id —")
    emit("  попередня одиниця повернулася в обіг, нова стала недоступною. "
         "Тут видно,")
    emit("  навіщо тригеру потрібні обидва записи OLD і NEW.")
    emit()

    # ---------------- Сценарій 4 ----------------
    emit("=" * 78)
    emit("СЦЕНАРІЙ 4. Гранична ситуація: перевищення кредитного ліміту")
    emit("=" * 78)
    emit("  Ліміт у тригерній функції — 100000.00. Оформлюємо оренду на "
         "суму 150000.00,")
    emit("  через що накопичена сума клієнта перевищить ліміт.")
    emit()
    emit("  SQL: INSERT INTO rental (client_id, equipment_id, rent_date, "
         "return_date, total_cost)")
    emit(f"       VALUES ({client_id}, {eq2}, DATE '2026-11-20', "
         "DATE '2026-11-25', 150000);")
    r3 = db.fetch_one(
        "INSERT INTO rental (client_id, equipment_id, rent_date, "
        "return_date, total_cost) VALUES (%s, %s, DATE '2026-11-20', "
        "DATE '2026-11-25', 150000) RETURNING rental_id", (client_id, eq2))
    emit(f"  Оренду #{r3['rental_id']} створено — операція НЕ скасована.")
    emit()
    show("Зведені показники клієнта (мали лишитися незмінними):",
         ST, (client_id,))
    emit()
    show("Протокол rental_audit:", AU)
    emit()
    emit("  Пояснення: обчислена курсорним циклом сума перевищила ліміт, "
         "тому функція")
    emit("  підняла виняток з кодом P0001. Його перехопив обробник "
         "WHEN raise_exception")
    emit("  у блоці EXCEPTION: оновлення client_stat скасовано, подію "
         "записано зі")
    emit("  ступенем WARN, але сама операція INSERT лишилася чинною, бо "
         "виняток не")
    emit("  вийшов за межі внутрішнього блоку BEGIN ... END.")
    emit()

    log = ROOT / "logs" / "trigger_demo.txt"
    log.parent.mkdir(exist_ok=True)
    log.write_text("\n".join(OUT), encoding="utf-8")
    print(f"\nПротокол збережено: {log}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
