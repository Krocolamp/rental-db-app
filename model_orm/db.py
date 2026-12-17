"""Сумісний із SQL-реалізацією службовий інтерфейс (model/db.py).

Controller використовує лише connect(), close() та server_version(),
тому ORM-реалізація надає ті самі назви.
"""
from __future__ import annotations

from sqlalchemy import text

from model_orm.base import close, engine, server_version, session_scope  # noqa: F401
from model.errors import ModelError  # noqa: F401


def connect():
    """Перевірити з'єднання: створити engine і виконати тестовий запит."""
    with session_scope() as s:
        s.execute(text("SELECT 1"))
    return engine()


def fetch_all(sql: str, params=None) -> list[dict]:
    with session_scope() as s:
        return [r._asdict() for r in s.execute(text(sql), params or {})]


def fetch_one(sql: str, params=None) -> dict | None:
    rows = fetch_all(sql, params)
    return rows[0] if rows else None


def explain(sql: str, params=None) -> str:
    with session_scope() as s:
        rows = s.execute(text("EXPLAIN (ANALYZE, BUFFERS) " + sql),
                         params or {})
        return "\n".join(r[0] for r in rows)
