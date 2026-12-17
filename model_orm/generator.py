"""Пакетна генерація даних у ORM-реалізації.

Згідно із завданням лабораторної роботи № 2, генерація 100 000 записів
залишається SQL-операцією PostgreSQL і не переписується на поелементне
створення об'єктів ORM. Тому модуль повторно використовує SQL-скрипти
РГР, виконуючи їх через з'єднання SQLAlchemy.
"""
from __future__ import annotations

from pathlib import Path

from sqlalchemy import text

from model.generator import _load_blocks  # той самий розбір SQL-файлу
from model_orm.base import session_scope, timed

_SQL_DIR = Path(__file__).resolve().parent.parent / "sql"


def _exec_script(sql: str, params: dict) -> int:
    from model.db import split_statements
    total = 0
    with session_scope() as s:
        for statement in split_statements(sql):
            res = s.execute(text(statement.replace("%(n)s", ":n")), params)
            if res.rowcount and res.rowcount > 0:
                total += res.rowcount
    return total


def generate(table: str, count: int) -> tuple[int, float]:
    blocks = _load_blocks()
    key = f"gen_{table}"
    if key not in blocks:
        from model.errors import ModelError
        raise ModelError("Для цієї таблиці генерація не передбачена.")
    sql = blocks[key]

    inserted, elapsed = timed(_exec_script, sql, {"n": count})
    attempts = 0
    while inserted < count and attempts < 10:
        more, ms = timed(_exec_script, sql, {"n": count - inserted})
        if more == 0:
            break
        inserted += more
        elapsed += ms
        attempts += 1
    return inserted, elapsed


def generate_all(categories: int, clients: int, equipment: int,
                 rentals: int) -> list[dict]:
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
    with session_scope() as s:
        s.execute(text("TRUNCATE rental, equipment, client, category "
                       "RESTART IDENTITY CASCADE"))


def analyze() -> None:
    with session_scope() as s:
        s.execute(text("ANALYZE"))
