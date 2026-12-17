"""Консольний інтерфейс користувача (компонент View).

View не звертається до бази даних і не містить SQL. Він лише виводить
дані, які передав Controller, і зчитує введення користувача.
"""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Sequence

LINE = "=" * 78
THIN = "-" * 78


# ---------------------------------------------------------------------
# Виведення
# ---------------------------------------------------------------------

def header(text: str) -> None:
    print("\n" + LINE)
    print(text.center(78))
    print(LINE)


def info(text: str) -> None:
    print(text)


def success(text: str) -> None:
    print(f"[OK] {text}")


def error(text: str) -> None:
    """Повідомлення про помилку. Системний текст винятку сюди не потрапляє."""
    print(f"[Помилка] {text}")


def pause() -> None:
    input("\nНатисніть Enter, щоб продовжити...")


def menu(title: str, items: Sequence[tuple[str, str]]) -> str:
    """Вивести меню та повернути вибір користувача."""
    header(title)
    for key, label in items:
        print(f"  {key:>2}. {label}")
    print(THIN)
    return input("Ваш вибір: ").strip()


def table(rows: Sequence[dict], columns: Sequence[str] | None = None,
          max_rows: int = 30) -> None:
    """Вивести набір рядків у вигляді таблиці."""
    if not rows:
        print("Записів не знайдено.")
        return

    cols = list(columns) if columns else list(rows[0].keys())
    shown = rows[:max_rows]

    widths = {}
    for c in cols:
        body = max((len(_fmt(r.get(c))) for r in shown), default=0)
        widths[c] = min(max(len(c), body), 30)

    print(THIN)
    print(" | ".join(c[:widths[c]].ljust(widths[c]) for c in cols))
    print(THIN)
    for r in shown:
        print(" | ".join(_fmt(r.get(c))[:widths[c]].ljust(widths[c])
                         for c in cols))
    print(THIN)
    if len(rows) > max_rows:
        print(f"Показано {max_rows} з {len(rows)} рядків.")
    else:
        print(f"Рядків: {len(rows)}")


def timing(ms: float) -> None:
    print(f"Час виконання запиту: {ms:.2f} мс")


def _fmt(value) -> str:
    if value is None:
        return "-"
    if isinstance(value, bool):
        return "так" if value else "ні"
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


# ---------------------------------------------------------------------
# Введення з перевіркою типів (валідація рівня застосунку)
# ---------------------------------------------------------------------

def ask_text(prompt: str, *, allow_empty: bool = False,
             default: str | None = None) -> str:
    while True:
        suffix = f" [{default}]" if default is not None else ""
        raw = input(f"{prompt}{suffix}: ").strip()
        if not raw and default is not None:
            return default
        if raw or allow_empty:
            return raw
        error("Значення не може бути порожнім.")


def ask_optional_text(prompt: str) -> str | None:
    raw = input(f"{prompt} (Enter — пропустити): ").strip()
    return raw or None


def ask_int(prompt: str, *, minimum: int | None = None,
            maximum: int | None = None, default: int | None = None) -> int:
    while True:
        suffix = f" [{default}]" if default is not None else ""
        raw = input(f"{prompt}{suffix}: ").strip()
        if not raw and default is not None:
            return default
        try:
            value = int(raw)
        except ValueError:
            error("Потрібно ввести ціле число.")
            continue
        if minimum is not None and value < minimum:
            error(f"Значення має бути не меншим за {minimum}.")
            continue
        if maximum is not None and value > maximum:
            error(f"Значення має бути не більшим за {maximum}.")
            continue
        return value


def ask_decimal(prompt: str, *, minimum: Decimal | None = None,
                default: Decimal | None = None) -> Decimal:
    while True:
        suffix = f" [{default}]" if default is not None else ""
        raw = input(f"{prompt}{suffix}: ").strip().replace(",", ".")
        if not raw and default is not None:
            return default
        try:
            value = Decimal(raw)
        except InvalidOperation:
            error("Потрібно ввести число, наприклад 450.00")
            continue
        if minimum is not None and value < minimum:
            error(f"Значення має бути не меншим за {minimum}.")
            continue
        return value


def ask_date(prompt: str, *, default: date | None = None) -> date:
    while True:
        suffix = f" [{default.isoformat()}]" if default else ""
        raw = input(f"{prompt} (РРРР-ММ-ДД){suffix}: ").strip()
        if not raw and default:
            return default
        try:
            return datetime.strptime(raw, "%Y-%m-%d").date()
        except ValueError:
            error("Неправильний формат дати. Приклад: 2026-01-15")


def ask_optional_date(prompt: str) -> date | None:
    while True:
        raw = input(f"{prompt} (РРРР-ММ-ДД, Enter — пропустити): ").strip()
        if not raw:
            return None
        try:
            return datetime.strptime(raw, "%Y-%m-%d").date()
        except ValueError:
            error("Неправильний формат дати. Приклад: 2026-01-15")


def ask_bool(prompt: str, *, default: bool | None = None) -> bool:
    hint = " [т/н]" if default is None else (" [Т/н]" if default else " [т/Н]")
    while True:
        raw = input(f"{prompt}{hint}: ").strip().lower()
        if not raw and default is not None:
            return default
        if raw in ("т", "так", "y", "yes", "1", "true"):
            return True
        if raw in ("н", "ні", "n", "no", "0", "false"):
            return False
        error("Введіть «т» або «н».")


def confirm(prompt: str) -> bool:
    return ask_bool(prompt, default=False)
