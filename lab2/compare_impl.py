"""Перевірка узгодженості двох реалізацій компонента Model.

Скрипт викликає однойменні функції SQL-реалізації (model) та
ORM-реалізації (model_orm) з однаковими аргументами і порівнює
структуру та вміст повернених значень.
"""
from __future__ import annotations

import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from model import entities as sql_entities, search as sql_search          # noqa: E402
from model_orm import entities as orm_entities, search as orm_search      # noqa: E402

OK, FAIL = "ЗБІГ", "РОЗБІЖНІСТЬ"


def norm(rows):
    """Звести значення до порівнюваного вигляду."""
    if isinstance(rows, list):
        return [tuple(sorted((k, str(v)) for k, v in r.items())) for r in rows]
    if isinstance(rows, dict):
        return tuple(sorted((k, str(v)) for k, v in rows.items()))
    return rows


def check(label, a, b):
    same = norm(a) == norm(b)
    n = len(a) if isinstance(a, list) else 1
    print(f"  {label:<46} {OK if same else FAIL:<13} рядків: {n}")
    return same


def main() -> int:
    print("Порівняння SQL- та ORM-реалізацій компонента Model\n")
    results = []

    print("CRUD-перегляд:")
    results.append(check("list_categories(10)",
                         sql_entities.list_categories(10),
                         orm_entities.list_categories(10)))
    results.append(check("list_clients(10)",
                         sql_entities.list_clients(10),
                         orm_entities.list_clients(10)))
    results.append(check("list_equipment(10)",
                         sql_entities.list_equipment(10),
                         orm_entities.list_equipment(10)))
    results.append(check("list_rentals(10)",
                         sql_entities.list_rentals(10),
                         orm_entities.list_rentals(10)))
    results.append(check("get_category(1)",
                         sql_entities.get_category(1),
                         orm_entities.get_category(1)))
    results.append(check("get_rental(1)",
                         sql_entities.get_rental(1),
                         orm_entities.get_rental(1)))
    results.append(check("table_stats()",
                         sql_entities.table_stats(),
                         orm_entities.table_stats()))

    print("\nПошукові запити:")
    d1, d2 = date(2024, 1, 1), date(2026, 11, 30)
    a, ms_sql = sql_search.search_rentals_by_client("Ко%", d1, d2, 20)
    b, ms_orm = orm_search.search_rentals_by_client("Ко%", d1, d2, 20)
    results.append(check("search_rentals_by_client", a, b))
    print(f"      час: SQL {ms_sql:7.2f} мс | ORM {ms_orm:7.2f} мс")

    a, ms_sql = sql_search.search_equipment("%лиж%", Decimal(0),
                                            Decimal(10000), True, 20)
    b, ms_orm = orm_search.search_equipment("%лиж%", Decimal(0),
                                            Decimal(10000), True, 20)
    results.append(check("search_equipment", a, b))
    print(f"      час: SQL {ms_sql:7.2f} мс | ORM {ms_orm:7.2f} мс")

    a, ms_sql = sql_search.revenue_by_category(d1, d2, Decimal(0))
    b, ms_orm = orm_search.revenue_by_category(d1, d2, Decimal(0))
    results.append(check("revenue_by_category", a, b))
    print(f"      час: SQL {ms_sql:7.2f} мс | ORM {ms_orm:7.2f} мс")

    a, ms_sql = sql_search.top_clients(d1, 40, 20)
    b, ms_orm = orm_search.top_clients(d1, 40, 20)
    results.append(check("top_clients", a, b))
    print(f"      час: SQL {ms_sql:7.2f} мс | ORM {ms_orm:7.2f} мс")

    a, ms_sql = sql_search.open_rentals("Trek%", 20)
    b, ms_orm = orm_search.open_rentals("Trek%", 20)
    results.append(check("open_rentals", a, b))
    print(f"      час: SQL {ms_sql:7.2f} мс | ORM {ms_orm:7.2f} мс")

    print(f"\nПідсумок: {sum(results)} з {len(results)} перевірок збіглися.")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
