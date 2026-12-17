"""Перетворення помилок PostgreSQL на зрозумілі користувачу повідомлення.

Компонент Model ніколи не передає системний текст винятку у View.
Натомість він підіймає ModelError із повідомленням українською.
"""
from __future__ import annotations

import psycopg
from psycopg import errors as pgerr


class ModelError(Exception):
    """Помилка рівня Model, придатна для показу користувачу."""

    def __init__(self, message: str, *, details: str = "") -> None:
        super().__init__(message)
        self.message = message
        self.details = details

    def __str__(self) -> str:
        return self.message


_TABLE_NAMES = {
    "category": "категорія",
    "equipment": "спорядження",
    "client": "клієнт",
    "rental": "оренда",
}

_CONSTRAINT_HINTS = {
    "uq_rental_client_equipment_date":
        "Цей клієнт уже орендував цю одиницю спорядження в зазначену дату.",
    "chk_rental_dates":
        "Дата повернення не може бути ранішою за дату видачі.",
    "chk_rental_cost":
        "Вартість оренди не може бути від'ємною.",
    "chk_equipment_price":
        "Добова вартість оренди має бути більшою за нуль.",
    "chk_category_deposit":
        "Розмір застави не може бути від'ємним.",
    "category_name_key":
        "Категорія з такою назвою вже існує.",
    "equipment_serial_number_key":
        "Одиниця спорядження з таким інвентарним номером уже існує.",
    "client_phone_key":
        "Клієнт із таким номером телефону вже зареєстрований.",
    "client_email_key":
        "Клієнт із такою адресою електронної пошти вже зареєстрований.",
    "fk_equipment_category":
        "Вказаної категорії не існує, або на неї посилаються інші записи.",
    "fk_rental_client":
        "Вказаного клієнта не існує, або на нього посилаються записи оренд.",
    "fk_rental_equipment":
        "Вказаної одиниці спорядження не існує, "
        "або на неї посилаються записи оренд.",
}


def _constraint_of(exc: psycopg.Error) -> str:
    diag = getattr(exc, "diag", None)
    return (getattr(diag, "constraint_name", None) or "") if diag else ""


def translate(exc: Exception) -> ModelError:
    """Перетворити виняток psycopg на ModelError із зрозумілим текстом."""
    if isinstance(exc, ModelError):
        return exc

    if isinstance(exc, psycopg.Error):
        constraint = _constraint_of(exc)
        hint = _CONSTRAINT_HINTS.get(constraint)
        details = f"{type(exc).__name__}: {constraint}".strip(": ")

        if hint:
            return ModelError(hint, details=details)

        if isinstance(exc, pgerr.ForeignKeyViolation):
            return ModelError(
                "Операцію заборонено: запис пов'язаний з іншими таблицями "
                "через зовнішній ключ.", details=details)
        if isinstance(exc, pgerr.UniqueViolation):
            return ModelError(
                "Запис із такими значеннями вже існує — порушено умову "
                "унікальності.", details=details)
        if isinstance(exc, pgerr.CheckViolation):
            return ModelError(
                "Введені значення не відповідають обмеженню CHECK, "
                "визначеному в схемі бази даних.", details=details)
        if isinstance(exc, pgerr.NotNullViolation):
            column = getattr(getattr(exc, "diag", None), "column_name", "") or ""
            suffix = f" (стовпець «{column}»)" if column else ""
            return ModelError(
                f"Не заповнено обов'язкове поле{suffix}.", details=details)
        if isinstance(exc, pgerr.InvalidTextRepresentation):
            return ModelError(
                "Введене значення має неправильний формат для свого типу "
                "даних.", details=details)
        if isinstance(exc, pgerr.OperationalError):
            return ModelError(
                "Не вдалося з'єднатися з базою даних. Перевірте, чи запущено "
                "сервер PostgreSQL і чи правильні параметри у файлі .env.",
                details=details)

        return ModelError(
            "Помилка бази даних. Операцію не виконано.", details=details)

    return ModelError("Непередбачена помилка застосунку.",
                      details=f"{type(exc).__name__}: {exc}")
