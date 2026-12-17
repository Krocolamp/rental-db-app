"""Керування з'єднанням з PostgreSQL засобами Psycopg 3.

Усі значення, що надходять від користувача, передаються до SQL
виключно параметрами драйвера. Конкатенація або інтерполяція рядків
у текст запиту не застосовується.
"""
from __future__ import annotations

import time
from contextlib import contextmanager
from typing import Any, Iterator, Sequence

import psycopg
from psycopg.rows import dict_row

from config import settings
from model.errors import ModelError, translate

_connection: psycopg.Connection | None = None


def connect() -> psycopg.Connection:
    """Повернути відкрите з'єднання, створивши його за потреби."""
    global _connection
    if _connection is None or _connection.closed:
        try:
            _connection = psycopg.connect(
                settings.conninfo(), row_factory=dict_row, autocommit=False)
        except Exception as exc:
            raise translate(exc) from exc
    return _connection


def close() -> None:
    global _connection
    if _connection is not None and not _connection.closed:
        _connection.close()
    _connection = None


@contextmanager
def cursor() -> Iterator[psycopg.Cursor]:
    """Курсор із автоматичним commit або rollback."""
    conn = connect()
    cur = conn.cursor()
    try:
        yield cur
        conn.commit()
    except Exception as exc:
        conn.rollback()
        raise translate(exc) from exc
    finally:
        cur.close()


def fetch_all(sql: str, params: Sequence[Any] | dict | None = None) -> list[dict]:
    with cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def fetch_one(sql: str, params: Sequence[Any] | dict | None = None) -> dict | None:
    with cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchone()


def execute(sql: str, params: Sequence[Any] | dict | None = None) -> int:
    """Виконати запит, що змінює дані. Повертає кількість зачеплених рядків."""
    with cursor() as cur:
        cur.execute(sql, params)
        return cur.rowcount


def fetch_timed(sql: str,
                params: Sequence[Any] | dict | None = None
                ) -> tuple[list[dict], float]:
    """Виконати SELECT і повернути рядки разом із часом виконання в мс."""
    conn = connect()
    cur = conn.cursor()
    try:
        started = time.perf_counter()
        cur.execute(sql, params)
        rows = cur.fetchall()
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        conn.commit()
        return rows, elapsed_ms
    except Exception as exc:
        conn.rollback()
        raise translate(exc) from exc
    finally:
        cur.close()


def execute_script_timed(sql: str,
                         params: dict | None = None) -> tuple[int, float]:
    """Виконати багатокомандний скрипт генерації даних.

    Повертає сумарну кількість вставлених рядків і час виконання в мс.
    Скрипт розбивається на окремі команди, бо кожна з них має власні
    іменовані параметри.
    """
    conn = connect()
    total = 0
    started = time.perf_counter()
    cur = conn.cursor()
    try:
        for statement in split_statements(sql):
            cur.execute(statement, params)
            if cur.rowcount and cur.rowcount > 0:
                total += cur.rowcount
        conn.commit()
        return total, (time.perf_counter() - started) * 1000.0
    except Exception as exc:
        conn.rollback()
        raise translate(exc) from exc
    finally:
        cur.close()


def split_statements(sql: str) -> list[str]:
    """Розбити SQL-скрипт на окремі команди, ігноруючи коментарі."""
    cleaned: list[str] = []
    for line in sql.splitlines():
        stripped = line.strip()
        if stripped.startswith("--"):
            continue
        cleaned.append(line)
    body = "\n".join(cleaned)
    return [s.strip() for s in body.split(";") if s.strip()]


def server_version() -> str:
    row = fetch_one("SELECT version() AS v")
    return row["v"] if row else "невідомо"


def explain(sql: str, params: Sequence[Any] | dict | None = None) -> str:
    """План виконання запиту — використовується в ЛР2."""
    with cursor() as cur:
        cur.execute("EXPLAIN (ANALYZE, BUFFERS) " + sql, params)
        return "\n".join(r["QUERY PLAN"] for r in cur.fetchall())


__all__ = ["connect", "close", "cursor", "fetch_all", "fetch_one", "execute",
           "fetch_timed", "execute_script_timed", "server_version", "explain",
           "ModelError"]
