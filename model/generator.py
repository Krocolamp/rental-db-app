"""Пакетна генерація псевдовипадкових тестових даних (компонент Model).

Дані формуються виключно засобами SQL PostgreSQL (generate_series,
random(), масиви та unnest) — мова програмування лише передає кількість
записів параметром і виконує скрипт.
"""
from __future__ import annotations

from pathlib import Path

from model import db

_SQL_DIR = Path(__file__).resolve().parent.parent / "sql"
_GENERATE_SQL = _SQL_DIR / "02_generate.sql"

# Назви блоків у файлі 02_generate.sql, які позначені коментарем [ім'я]
_BLOCKS = ("gen_category", "gen_client", "gen_equipment", "gen_rental")


def _load_blocks() -> dict[str, str]:
    """Розібрати SQL-файл на іменовані блоки за мітками -- [ім'я]."""
    text = _GENERATE_SQL.read_text(encoding="utf-8")
    blocks: dict[str, str] = {}
    current: str | None = None
    buffer: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("-- [") and "]" in stripped:
            if current:
                blocks[current] = "\n".join(buffer)
            current = stripped[stripped.index("[") + 1:stripped.index("]")]
            buffer = []
            continue
        if current:
            buffer.append(line)
    if current:
        blocks[current] = "\n".join(buffer)
    return {k: v for k, v in blocks.items() if k in _BLOCKS}


def generate(table: str, count: int) -> tuple[int, float]:
    """Згенерувати count записів у зазначеній таблиці.

    Повертає (кількість вставлених рядків, час виконання в мс).
    """
    blocks = _load_blocks()
    key = f"gen_{table}"
    if key not in blocks:
        from model.errors import ModelError
        raise ModelError("Для цієї таблиці генерація не передбачена.")

    sql = blocks[key]
    inserted, elapsed = db.execute_script_timed(sql, {"n": count})

    # Частина рядків може не вставитися через ON CONFLICT DO NOTHING
    # (випадкові комбінації, що порушують UNIQUE). Добираємо різницю,
    # доки не буде досягнуто замовленої кількості.
    attempts = 0
    while inserted < count and attempts < 10:
        deficit = count - inserted
        more, ms = db.execute_script_timed(sql, {"n": deficit})
        inserted += more
        elapsed += ms
        attempts += 1
        if more == 0:
            break
    return inserted, elapsed


def generate_all(categories: int, clients: int, equipment: int,
                 rentals: int) -> list[dict]:
    """Послідовно наповнити всі таблиці з дотриманням зовнішніх ключів."""
    plan = [("category", categories), ("client", clients),
            ("equipment", equipment), ("rental", rentals)]
    result = []
    for table, n in plan:
        if n <= 0:
            continue
        inserted, ms = generate(table, n)
        result.append({"table": table, "requested": n,
                       "inserted": inserted, "ms": round(ms, 2)})
    return result


def truncate_all() -> None:
    """Очистити всі таблиці (для повторних вимірювань)."""
    db.execute("TRUNCATE rental, equipment, client, category RESTART IDENTITY CASCADE")


def analyze() -> None:
    """Оновити статистику планувальника після масового завантаження."""
    db.execute("ANALYZE")
