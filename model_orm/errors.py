"""Обробка помилок у ORM-реалізації Model.

Клас ModelError та тексти повідомлень повністю успадковані від
SQL-реалізації (model/errors.py), щоб Controller і View отримували
однакові повідомлення незалежно від обраного механізму доступу до даних.
"""
from __future__ import annotations

from model.errors import ModelError, _CONSTRAINT_HINTS  # noqa: F401

try:
    from sqlalchemy.exc import DBAPIError, SQLAlchemyError
except ImportError:  # pragma: no cover
    SQLAlchemyError = DBAPIError = ()


def _constraint_of(exc: Exception) -> str:
    """Витягти назву порушеного обмеження з діагностики драйвера."""
    orig = getattr(exc, "orig", None)
    diag = getattr(orig, "diag", None)
    return (getattr(diag, "constraint_name", None) or "") if diag else ""


def translate(exc: Exception) -> ModelError:
    """Перетворити виняток SQLAlchemy на ModelError із зрозумілим текстом."""
    if isinstance(exc, ModelError):
        return exc

    if isinstance(exc, SQLAlchemyError):
        constraint = _constraint_of(exc)
        details = f"{type(exc).__name__}: {constraint}".strip(": ")
        hint = _CONSTRAINT_HINTS.get(constraint)
        if hint:
            return ModelError(hint, details=details)

        name = type(exc).__name__
        if name == "IntegrityError":
            return ModelError(
                "Операцію заборонено: порушено обмеження цілісності, "
                "визначене в схемі бази даних.", details=details)
        if name == "DataError":
            return ModelError(
                "Введене значення має неправильний формат для свого типу "
                "даних.", details=details)
        if name in ("OperationalError", "InterfaceError"):
            return ModelError(
                "Не вдалося з'єднатися з базою даних. Перевірте, чи запущено "
                "сервер PostgreSQL і чи правильні параметри у файлі .env.",
                details=details)
        return ModelError("Помилка бази даних. Операцію не виконано.",
                          details=details)

    return ModelError("Непередбачена помилка застосунку.",
                      details=f"{type(exc).__name__}: {exc}")
