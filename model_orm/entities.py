"""CRUD-операції засобами SQLAlchemy ORM.

Назви функцій, параметри та структура повернених значень збігаються з
SQL-реалізацією (model/entities.py), тому Controller працює з цим модулем
без жодних змін. Повертаються ті самі прості структури: list[dict],
dict | None, int, bool.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import delete, func, select

from model.errors import ModelError
from model_orm.base import session_scope
from model_orm.models import Category, Client, Equipment, Rental

# =====================================================================
# category
# =====================================================================

def _cat_dict(c: Category) -> dict:
    return {"category_id": c.category_id, "name": c.name,
            "deposit_amount": c.deposit_amount}


def list_categories(limit: int = 50, offset: int = 0) -> list[dict]:
    with session_scope() as s:
        stmt = (select(Category).order_by(Category.category_id)
                .limit(limit).offset(offset))
        return [_cat_dict(c) for c in s.scalars(stmt)]


def get_category(category_id: int) -> dict | None:
    with session_scope() as s:
        c = s.get(Category, category_id)
        return _cat_dict(c) if c else None


def create_category(name: str, deposit_amount: Decimal) -> int:
    with session_scope() as s:
        c = Category(name=name, deposit_amount=deposit_amount)
        s.add(c)
        s.flush()
        return c.category_id


def update_category(category_id: int, name: str,
                    deposit_amount: Decimal) -> bool:
    with session_scope() as s:
        c = s.get(Category, category_id)
        if c is None:
            return False
        c.name = name
        c.deposit_amount = deposit_amount
        return True


def delete_category(category_id: int) -> bool:
    with session_scope() as s:
        c = s.get(Category, category_id)
        if c is None:
            return False
        s.delete(c)
        return True


# =====================================================================
# client
# =====================================================================

def _cli_dict(c: Client) -> dict:
    return {"client_id": c.client_id, "last_name": c.last_name,
            "first_name": c.first_name, "phone": c.phone, "email": c.email}


def list_clients(limit: int = 50, offset: int = 0) -> list[dict]:
    with session_scope() as s:
        stmt = (select(Client).order_by(Client.client_id)
                .limit(limit).offset(offset))
        return [_cli_dict(c) for c in s.scalars(stmt)]


def get_client(client_id: int) -> dict | None:
    with session_scope() as s:
        c = s.get(Client, client_id)
        return _cli_dict(c) if c else None


def create_client(last_name: str, first_name: str, phone: str,
                  email: str | None) -> int:
    with session_scope() as s:
        c = Client(last_name=last_name, first_name=first_name,
                   phone=phone, email=email)
        s.add(c)
        s.flush()
        return c.client_id


def update_client(client_id: int, last_name: str, first_name: str,
                  phone: str, email: str | None) -> bool:
    with session_scope() as s:
        c = s.get(Client, client_id)
        if c is None:
            return False
        c.last_name, c.first_name = last_name, first_name
        c.phone, c.email = phone, email
        return True


def delete_client(client_id: int) -> bool:
    with session_scope() as s:
        c = s.get(Client, client_id)
        if c is None:
            return False
        s.delete(c)
        return True


# =====================================================================
# equipment
# =====================================================================

def _eq_dict(e: Equipment, category_name: str | None = None) -> dict:
    return {"equipment_id": e.equipment_id, "category_id": e.category_id,
            "category_name": category_name if category_name is not None
                             else e.category.name,
            "model": e.model, "serial_number": e.serial_number,
            "price_per_day": e.price_per_day,
            "is_available": e.is_available}


def list_equipment(limit: int = 50, offset: int = 0) -> list[dict]:
    with session_scope() as s:
        stmt = (select(Equipment, Category.name)
                .join(Category, Category.category_id == Equipment.category_id)
                .order_by(Equipment.equipment_id).limit(limit).offset(offset))
        return [_eq_dict(e, name) for e, name in s.execute(stmt)]


def get_equipment(equipment_id: int) -> dict | None:
    with session_scope() as s:
        stmt = (select(Equipment, Category.name)
                .join(Category, Category.category_id == Equipment.category_id)
                .where(Equipment.equipment_id == equipment_id))
        row = s.execute(stmt).first()
        return _eq_dict(row[0], row[1]) if row else None


def create_equipment(category_id: int, model: str, serial_number: str,
                     price_per_day: Decimal, is_available: bool = True) -> int:
    with session_scope() as s:
        e = Equipment(category_id=category_id, model=model,
                      serial_number=serial_number,
                      price_per_day=price_per_day, is_available=is_available)
        s.add(e)
        s.flush()
        return e.equipment_id


def update_equipment(equipment_id: int, category_id: int, model: str,
                     serial_number: str, price_per_day: Decimal,
                     is_available: bool) -> bool:
    with session_scope() as s:
        e = s.get(Equipment, equipment_id)
        if e is None:
            return False
        e.category_id, e.model = category_id, model
        e.serial_number, e.price_per_day = serial_number, price_per_day
        e.is_available = is_available
        return True


def delete_equipment(equipment_id: int) -> bool:
    with session_scope() as s:
        e = s.get(Equipment, equipment_id)
        if e is None:
            return False
        s.delete(e)
        return True


# =====================================================================
# rental
# =====================================================================

def _rent_dict(r: Rental, client_name: str, model: str) -> dict:
    return {"rental_id": r.rental_id, "client_id": r.client_id,
            "client_name": client_name, "equipment_id": r.equipment_id,
            "model": model, "rent_date": r.rent_date,
            "return_date": r.return_date, "total_cost": r.total_cost}


_RENT_SELECT = (select(Rental,
                       (Client.last_name + " " + Client.first_name)
                       .label("client_name"),
                       Equipment.model)
                .join(Client, Client.client_id == Rental.client_id)
                .join(Equipment,
                      Equipment.equipment_id == Rental.equipment_id))


def list_rentals(limit: int = 50, offset: int = 0) -> list[dict]:
    with session_scope() as s:
        stmt = _RENT_SELECT.order_by(Rental.rental_id).limit(limit).offset(offset)
        return [_rent_dict(r, nm, md) for r, nm, md in s.execute(stmt)]


def get_rental(rental_id: int) -> dict | None:
    with session_scope() as s:
        row = s.execute(_RENT_SELECT.where(Rental.rental_id == rental_id)).first()
        return _rent_dict(row[0], row[1], row[2]) if row else None


def create_rental(client_id: int, equipment_id: int, rent_date: date,
                  return_date: date | None,
                  total_cost: Decimal | None) -> int:
    with session_scope() as s:
        r = Rental(client_id=client_id, equipment_id=equipment_id,
                   rent_date=rent_date, return_date=return_date,
                   total_cost=total_cost)
        s.add(r)
        s.flush()
        return r.rental_id


def update_rental(rental_id: int, client_id: int, equipment_id: int,
                  rent_date: date, return_date: date | None,
                  total_cost: Decimal | None) -> bool:
    with session_scope() as s:
        r = s.get(Rental, rental_id)
        if r is None:
            return False
        r.client_id, r.equipment_id = client_id, equipment_id
        r.rent_date, r.return_date = rent_date, return_date
        r.total_cost = total_cost
        return True


def delete_rental(rental_id: int) -> bool:
    with session_scope() as s:
        r = s.get(Rental, rental_id)
        if r is None:
            return False
        s.delete(r)
        return True


# =====================================================================
# Службові
# =====================================================================

_MODELS = {"category": Category, "client": Client,
           "equipment": Equipment, "rental": Rental}


def count_rows(table: str) -> int:
    cls = _MODELS.get(table)
    if cls is None:
        raise ModelError("Невідома таблиця.")
    with session_scope() as s:
        return s.execute(select(func.count()).select_from(cls)).scalar_one()


def table_stats() -> list[dict]:
    return [{"table": t, "rows": count_rows(t)} for t in _MODELS]
