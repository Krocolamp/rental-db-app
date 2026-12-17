"""Налаштування engine та сесій SQLAlchemy.

Параметри підключення беруться з того самого файлу .env, що й у
SQL-реалізації, тому перемикання між реалізаціями не потребує
жодних змін у конфігурації.
"""
from __future__ import annotations

import time
from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from config import settings
from model_orm.errors import translate

_engine = None
_Session: sessionmaker | None = None


def url() -> str:
    """URL підключення у форматі SQLAlchemy (драйвер psycopg 3)."""
    from urllib.parse import quote_plus

    auth = quote_plus(settings.user)
    if settings.password:
        auth += f":{quote_plus(settings.password)}"

    if settings.host.startswith("/"):
        # з'єднання через сокет Unix: шлях передається параметром host
        return (f"postgresql+psycopg://{auth}@/{settings.dbname}"
                f"?host={quote_plus(settings.host)}&port={settings.port}")
    return (f"postgresql+psycopg://{auth}@{settings.host}:{settings.port}"
            f"/{settings.dbname}")


def engine():
    global _engine, _Session
    if _engine is None:
        _engine = create_engine(url(), echo=False, future=True,
                                pool_pre_ping=True)
        _Session = sessionmaker(bind=_engine, expire_on_commit=False)
    return _engine


def session_factory() -> sessionmaker:
    engine()
    return _Session


@contextmanager
def session_scope() -> Iterator[Session]:
    """Сесія з автоматичними commit і rollback."""
    s = session_factory()()
    try:
        yield s
        s.commit()
    except Exception as exc:
        s.rollback()
        raise translate(exc) from exc
    finally:
        s.close()


def timed(fn, *args, **kwargs):
    """Виконати операцію і повернути (результат, час у мілісекундах)."""
    started = time.perf_counter()
    result = fn(*args, **kwargs)
    return result, (time.perf_counter() - started) * 1000.0


def close() -> None:
    global _engine, _Session
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _Session = None


def server_version() -> str:
    with session_scope() as s:
        return s.execute(text("SELECT version()")).scalar_one()
