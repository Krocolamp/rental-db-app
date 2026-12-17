"""Пошукові запити засобами SQLAlchemy ORM.

Назви функцій, параметри та формат результату (кортеж із переліку
рядків і часу виконання в мілісекундах) збігаються з SQL-реалізацією
model/search.py. Значення фільтрів передаються до SQL параметрами —
SQLAlchemy формує зв'язані параметри автоматично, тому підстановка
введеного користувачем тексту в запит не відбувається.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import String, and_, cast, func, literal_column, select

from model_orm.base import session_scope, timed
from model_orm.models import Category, Client, Equipment, Rental

_CLIENT_NAME = (Client.last_name + " " + Client.first_name).label("client_name")


def search_rentals_by_client(pattern: str, date_from: date, date_to: date,
                             limit: int = 50) -> tuple[list[dict], float]:
    """Пошук оренд за шаблоном прізвища та діапазоном дат видачі."""
    stmt = (select(Rental.rental_id, _CLIENT_NAME, Client.phone,
                   Equipment.model, Rental.rent_date, Rental.return_date,
                   Rental.total_cost)
            .join(Client, Client.client_id == Rental.client_id)
            .join(Equipment, Equipment.equipment_id == Rental.equipment_id)
            .where(and_(Client.last_name.ilike(pattern),
                        Rental.rent_date.between(date_from, date_to)))
            .order_by(Rental.rent_date.desc(), Rental.rental_id)
            .limit(limit))

    def run():
        with session_scope() as s:
            return [r._asdict() for r in s.execute(stmt)]

    rows, ms = timed(run)
    return rows, ms


def search_equipment(category_pattern: str, price_from: Decimal,
                     price_to: Decimal, is_available: bool,
                     limit: int = 50) -> tuple[list[dict], float]:
    """Пошук спорядження за категорією, ціною та ознакою доступності."""
    stmt = (select(Equipment.equipment_id,
                   Category.name.label("category_name"),
                   Equipment.model, Equipment.serial_number,
                   Equipment.price_per_day, Equipment.is_available)
            .join(Category, Category.category_id == Equipment.category_id)
            .where(and_(Category.name.ilike(category_pattern),
                        Equipment.price_per_day.between(price_from, price_to),
                        Equipment.is_available == is_available))
            .order_by(Equipment.price_per_day.desc(), Equipment.equipment_id)
            .limit(limit))

    def run():
        with session_scope() as s:
            return [r._asdict() for r in s.execute(stmt)]

    return timed(run)


def revenue_by_category(date_from: date, date_to: date,
                        min_revenue: Decimal) -> tuple[list[dict], float]:
    """Звіт про виручку за категоріями з відбором за мінімальною сумою."""
    total = func.sum(Rental.total_cost).label("total_revenue")
    stmt = (select(Category.name.label("category_name"),
                   func.count().label("rentals_count"),
                   func.count(func.distinct(Rental.client_id))
                       .label("clients_count"),
                   func.round(func.avg(Rental.total_cost), 2).label("avg_cost"),
                   total)
            .join(Equipment, Equipment.equipment_id == Rental.equipment_id)
            .join(Category, Category.category_id == Equipment.category_id)
            .where(and_(Rental.rent_date.between(date_from, date_to),
                        Rental.total_cost.is_not(None)))
            .group_by(Category.name)
            .having(func.sum(Rental.total_cost) >= min_revenue)
            .order_by(total.desc()))

    def run():
        with session_scope() as s:
            return [r._asdict() for r in s.execute(stmt)]

    return timed(run)


def top_clients(since: date, min_rentals: int,
                limit: int = 20) -> tuple[list[dict], float]:
    """Клієнти з найбільшою сумою оренд починаючи із заданої дати."""
    spent = func.sum(func.coalesce(Rental.total_cost, 0)).label("spent")
    cnt = func.count().label("rentals_count")
    stmt = (select(Client.client_id, _CLIENT_NAME, cnt, spent,
                   func.max(Rental.rent_date).label("last_rent_date"))
            .join(Rental, Rental.client_id == Client.client_id)
            .where(Rental.rent_date >= since)
            .group_by(Client.client_id, Client.last_name, Client.first_name)
            .having(func.count() >= min_rentals)
            .order_by(spent.desc(), cnt.desc())
            .limit(limit))

    def run():
        with session_scope() as s:
            return [r._asdict() for r in s.execute(stmt)]

    return timed(run)


def open_rentals(model_pattern: str,
                 limit: int = 50) -> tuple[list[dict], float]:
    """Оренди без дати повернення за шаблоном моделі спорядження."""
    days_out = (func.current_date() - Rental.rent_date).label("days_out")
    stmt = (select(Rental.rental_id, _CLIENT_NAME, Equipment.model,
                   Category.name.label("category_name"),
                   Rental.rent_date, days_out)
            .join(Client, Client.client_id == Rental.client_id)
            .join(Equipment, Equipment.equipment_id == Rental.equipment_id)
            .join(Category, Category.category_id == Equipment.category_id)
            .where(and_(Rental.return_date.is_(None),
                        Equipment.model.ilike(model_pattern)))
            .order_by(days_out.desc())
            .limit(limit))

    def run():
        with session_scope() as s:
            return [r._asdict() for r in s.execute(stmt)]

    return timed(run)
