"""Службовий скрипт: виконати SQL-файл над базою даних застосунку.

Використовується для застосування sql/01_extend_schema.sql.
"""
import sys
from pathlib import Path

from model import db


def main() -> int:
    if len(sys.argv) < 2:
        print("Вкажіть шлях до SQL-файлу.")
        return 2
    path = Path(sys.argv[1])
    if not path.exists():
        print(f"Файл не знайдено: {path}")
        return 2
    sql = path.read_text(encoding="utf-8")
    statements = db.split_statements(sql)
    print(f"Файл: {path.name}, команд: {len(statements)}")
    for i, st in enumerate(statements, 1):
        head = " ".join(st.split())[:70]
        db.execute(st)
        print(f"  [{i}/{len(statements)}] {head} ... OK")
    cols = db.fetch_all(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_name = 'equipment' ORDER BY ordinal_position")
    print("\nСтовпці таблиці equipment:")
    for c in cols:
        print(f"  {c['column_name']:<16} {c['data_type']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
