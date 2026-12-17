"""CRUD-операції над таблицями бази даних (компонент Model).

Інтерфейс цього модуля є контрактом, на який спирається Controller:
назви функцій, параметри та структура повернених значень не змінюються.
У ЛР2 цей самий інтерфейс буде реалізовано засобами SQLAlchemy ORM.

Угоди:
    * list_*   -> list[dict]
    * get_*    -> dict | None
    * create_* -> int (ідентифікатор створеного запису)
    * update_* -> bool (чи було оновлено запис)
    * delete_* -> bool (чи було вилучено запис)
Усі помилки підіймаються як ModelError з текстом, придатним для показу.
"""
from __future__ import annotations

from decimal import Decimal
from datetime import date

from model import db
from model.errors import ModelError

# =====================================================================
# category
# =====================================================================

def list_categories(limit: int = 50, offset: int = 0) -> list[dict]:
    return db.fetch_all(
        """SELECT category_id, name, deposit_amount
             FROM category
            ORDER BY category_id
            LIMIT %s OFFSET %s""", (limit, offset))


def get_category(category_id: int) -> dict | None:
    return db.fetch_one(
        """SELECT category_id, name, deposit_amount
             FROM category WHERE category_id = %s""", (category_id,))


def create_category(name: str, deposit_amount: Decimal) -> int:
    row = db.fetch_one(
        """INSERT INTO category (name, deposit_amount)
           VALUES (%s, %s) RETURNING category_id""", (name, deposit_amount))
    return row["category_id"]


def update_category(category_id: int, name: str,
                    deposit_amount: Decimal) -> bool:
    return db.execute(
        """UPDATE category SET name = %s, deposit_amount = %s
            WHERE category_id = %s""",
        (name, deposit_amount, category_id)) > 0


def delete_category(category_id: int) -> bool:
    return db.execute("DELETE FROM category WHERE category_id = %s",
                      (category_id,)) > 0


# =====================================================================
# client
# =====================================================================

def list_clients(limit: int = 50, offset: int = 0) -> list[dict]:
    return db.fetch_all(
        """SELECT client_id, last_name, first_name, phone, email
             FROM client
            ORDER BY client_id
            LIMIT %s OFFSET %s""", (limit, offset))


def get_client(client_id: int) -> dict | None:
    return db.fetch_one(
        """SELECT client_id, last_name, first_name, phone, email
             FROM client WHERE client_id = %s""", (client_id,))


def create_client(last_name: str, first_name: str, phone: str,
                  email: str | None) -> int:
    row = db.fetch_one(
        """INSERT INTO client (last_name, first_name, phone, email)
           VALUES (%s, %s, %s, %s) RETURNING client_id""",
        (last_name, first_name, phone, email))
    return row["client_id"]


def update_client(client_id: int, last_name: str, first_name: str,
                  phone: str, email: str | None) -> bool:
    return db.execute(
        """UPDATE client
              SET last_name = %s, first_name = %s, phone = %s, email = %s
            WHERE client_id = %s""",
        (last_name, first_name, phone, email, client_id)) > 0


def delete_client(client_id: int) -> bool:
    return db.execute("DELETE FROM client WHERE client_id = %s",
                      (client_id,)) > 0


# =====================================================================
# equipment
# =====================================================================

def list_equipment(limit: int = 50, offset: int = 0) -> list[dict]:
    return db.fetch_all(
        """SELECT e.equipment_id, e.category_id, c.name AS category_name,
                  e.model, e.serial_number, e.price_per_day, e.is_available
             FROM equipment e
             JOIN category c ON c.category_id = e.category_id
            ORDER BY e.equipment_id
            LIMIT %s OFFSET %s""", (limit, offset))


def get_equipment(equipment_id: int) -> dict | None:
    return db.fetch_one(
        """SELECT e.equipment_id, e.category_id, c.name AS category_name,
                  e.model, e.serial_number, e.price_per_day, e.is_available
             FROM equipment e
             JOIN category c ON c.category_id = e.category_id
            WHERE e.equipment_id = %s""", (equipment_id,))


def create_equipment(category_id: int, model: str, serial_number: str,
                     price_per_day: Decimal, is_available: bool = True) -> int:
    row = db.fetch_one(
        """INSERT INTO equipment
               (category_id, model, serial_number, price_per_day, is_available)
           VALUES (%s, %s, %s, %s, %s) RETURNING equipment_id""",
        (category_id, model, serial_number, price_per_day, is_available))
    return row["equipment_id"]


def update_equipment(equipment_id: int, category_id: int, model: str,
                     serial_number: str, price_per_day: Decimal,
                     is_available: bool) -> bool:
    return db.execute(
        """UPDATE equipment
              SET category_id = %s, model = %s, serial_number = %s,
                  price_per_day = %s, is_available = %s
            WHERE equipment_id = %s""",
        (category_id, model, serial_number, price_per_day, is_available,
         equipment_id)) > 0


def delete_equipment(equipment_id: int) -> bool:
    return db.execute("DELETE FROM equipment WHERE equipment_id = %s",
                      (equipment_id,)) > 0


# =====================================================================
# rental
# =====================================================================

def list_rentals(limit: int = 50, offset: int = 0) -> list[dict]:
    return db.fetch_all(
        """SELECT r.rental_id, r.client_id,
                  c.last_name || ' ' || c.first_name AS client_name,
                  r.equipment_id, e.model,
                  r.rent_date, r.return_date, r.total_cost
             FROM rental r
             JOIN client c    ON c.client_id = r.client_id
             JOIN equipment e ON e.equipment_id = r.equipment_id
            ORDER BY r.rental_id
            LIMIT %s OFFSET %s""", (limit, offset))


def get_rental(rental_id: int) -> dict | None:
    return db.fetch_one(
        """SELECT r.rental_id, r.client_id,
                  c.last_name || ' ' || c.first_name AS client_name,
                  r.equipment_id, e.model,
                  r.rent_date, r.return_date, r.total_cost
             FROM rental r
             JOIN client c    ON c.client_id = r.client_id
             JOIN equipment e ON e.equipment_id = r.equipment_id
            WHERE r.rental_id = %s""", (rental_id,))


def create_rental(client_id: int, equipment_id: int, rent_date: date,
                  return_date: date | None,
                  total_cost: Decimal | None) -> int:
    row = db.fetch_one(
        """INSERT INTO rental
               (client_id, equipment_id, rent_date, return_date, total_cost)
           VALUES (%s, %s, %s, %s, %s) RETURNING rental_id""",
        (client_id, equipment_id, rent_date, return_date, total_cost))
    return row["rental_id"]


def update_rental(rental_id: int, client_id: int, equipment_id: int,
                  rent_date: date, return_date: date | None,
                  total_cost: Decimal | None) -> bool:
    return db.execute(
        """UPDATE rental
              SET client_id = %s, equipment_id = %s, rent_date = %s,
                  return_date = %s, total_cost = %s
            WHERE rental_id = %s""",
        (client_id, equipment_id, rent_date, return_date, total_cost,
         rental_id)) > 0


def delete_rental(rental_id: int) -> bool:
    return db.execute("DELETE FROM rental WHERE rental_id = %s",
                      (rental_id,)) > 0


# =====================================================================
# Службові
# =====================================================================

def count_rows(table: str) -> int:
    """Кількість рядків у таблиці. Назва таблиці перевіряється за списком,
    щоб виключити підстановку довільного тексту в SQL."""
    allowed = {"category", "client", "equipment", "rental"}
    if table not in allowed:
        raise ModelError("Невідома таблиця.")
    row = db.fetch_one(f"SELECT count(*) AS n FROM {table}")
    return row["n"]


def table_stats() -> list[dict]:
    return [{"table": t, "rows": count_rows(t)}
            for t in ("category", "client", "equipment", "rental")]
