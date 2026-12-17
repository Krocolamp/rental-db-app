"""Налаштування підключення до PostgreSQL.

Параметри читаються зі змінних середовища (файл .env), щоб паролі
та інші секретні дані не потрапляли до репозиторію.
"""
from __future__ import annotations

import os
from pathlib import Path


def _load_dotenv(path: Path) -> None:
    """Мінімальний зчитувач .env без зовнішніх залежностей."""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv(Path(__file__).resolve().parent / ".env")


class Settings:
    """Параметри з'єднання з базою даних."""

    host: str = os.environ.get("PGHOST", "localhost")
    port: int = int(os.environ.get("PGPORT", "5432"))
    dbname: str = os.environ.get("PGDATABASE", "rental_db")
    user: str = os.environ.get("PGUSER", "postgres")
    password: str = os.environ.get("PGPASSWORD", "")

    @classmethod
    def conninfo(cls) -> str:
        return (
            f"host={cls.host} port={cls.port} dbname={cls.dbname} "
            f"user={cls.user} password={cls.password}"
        )

    @classmethod
    def describe(cls) -> str:
        """Опис з'єднання без пароля — для виведення користувачу."""
        return f"{cls.user}@{cls.host}:{cls.port}/{cls.dbname}"


settings = Settings()
