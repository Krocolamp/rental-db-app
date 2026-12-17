"""Параметризовані пошукові запити (компонент Model).

Кожна функція повертає кортеж (рядки, час_виконання_мс).
Усі значення фільтрів передаються до SQL параметрами Psycopg;
текст запиту не формується конкатенацією введених користувачем даних.

Покриття типів умов за вимогою РГР:
    * рядкові     — LIKE/ILIKE за шаблоном (прізвище, модель);
    * числові     — пошук у діапазоні (вартість, сума);
    * дати        — пошук у діапазоні (дата видачі);
    * логічні     — за значенням True/False (equipment.is_available);
    * агрегування — GROUP BY з HAVING (звіт за категоріями).
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from model import db

# ---------------------------------------------------------------------
# Запит 1. Оренди за прізвищем клієнта (LIKE) та діапазоном дат видачі.
#          Три таблиці: rental + client + equipment.
# ---------------------------------------------------------------------
SQL_RENTALS_BY_CLIENT = """
SELECT r.rental_id,
       c.last_name || ' ' || c.first_name AS client_name,
       c.phone,
       e.model,
       r.rent_date,
       r.return_date,
       r.total_cost
  FROM rental r
  JOIN client    c ON c.client_id    = r.client_id
  JOIN equipment e ON e.equipment_id = r.equipment_id
 WHERE c.last_name ILIKE %(pattern)s
   AND r.rent_date BETWEEN %(date_from)s AND %(date_to)s
 ORDER BY r.rent_date DESC, r.rental_id
 LIMIT %(limit)s
"""


def search_rentals_by_client(pattern: str, date_from: date, date_to: date,
                             limit: int = 50) -> tuple[list[dict], float]:
    """Пошук оренд за шаблоном прізвища та діапазоном дат видачі."""
    return db.fetch_timed(SQL_RENTALS_BY_CLIENT, {
        "pattern": pattern,
        "date_from": date_from,
        "date_to": date_to,
        "limit": limit,
    })


# ---------------------------------------------------------------------
# Запит 2. Спорядження за категорією, діапазоном ціни та доступністю.
#          Дві таблиці: equipment + category.
#          Поєднує рядкову умову, числовий діапазон і логічне значення.
# ---------------------------------------------------------------------
SQL_EQUIPMENT_SEARCH = """
SELECT e.equipment_id,
       c.name AS category_name,
       e.model,
       e.serial_number,
       e.price_per_day,
       e.is_available
  FROM equipment e
  JOIN category c ON c.category_id = e.category_id
 WHERE c.name ILIKE %(category_pattern)s
   AND e.price_per_day BETWEEN %(price_from)s AND %(price_to)s
   AND e.is_available = %(is_available)s
 ORDER BY e.price_per_day DESC, e.equipment_id
 LIMIT %(limit)s
"""


def search_equipment(category_pattern: str, price_from: Decimal,
                     price_to: Decimal, is_available: bool,
                     limit: int = 50) -> tuple[list[dict], float]:
    """Пошук спорядження за категорією, ціною та ознакою доступності."""
    return db.fetch_timed(SQL_EQUIPMENT_SEARCH, {
        "category_pattern": category_pattern,
        "price_from": price_from,
        "price_to": price_to,
        "is_available": is_available,
        "limit": limit,
    })


# ---------------------------------------------------------------------
# Запит 3. Агрегований звіт за категоріями спорядження.
#          Чотири таблиці: rental + equipment + category (+ client).
#          GROUP BY з HAVING за сумою виручки.
# ---------------------------------------------------------------------
SQL_REVENUE_BY_CATEGORY = """
SELECT c.name                                   AS category_name,
       count(*)                                 AS rentals_count,
       count(DISTINCT r.client_id)              AS clients_count,
       round(avg(r.total_cost), 2)              AS avg_cost,
       sum(r.total_cost)                        AS total_revenue
  FROM rental r
  JOIN equipment e ON e.equipment_id = r.equipment_id
  JOIN category  c ON c.category_id  = e.category_id
 WHERE r.rent_date BETWEEN %(date_from)s AND %(date_to)s
   AND r.total_cost IS NOT NULL
 GROUP BY c.name
HAVING sum(r.total_cost) >= %(min_revenue)s
 ORDER BY total_revenue DESC
"""


def revenue_by_category(date_from: date, date_to: date,
                        min_revenue: Decimal) -> tuple[list[dict], float]:
    """Звіт про виручку за категоріями з відбором за мінімальною сумою."""
    return db.fetch_timed(SQL_REVENUE_BY_CATEGORY, {
        "date_from": date_from,
        "date_to": date_to,
        "min_revenue": min_revenue,
    })


# ---------------------------------------------------------------------
# Запит 4. Найактивніші клієнти за період (сортування та агрегування).
# ---------------------------------------------------------------------
SQL_TOP_CLIENTS = """
SELECT c.client_id,
       c.last_name || ' ' || c.first_name AS client_name,
       count(*)                           AS rentals_count,
       sum(coalesce(r.total_cost, 0))     AS spent,
       max(r.rent_date)                   AS last_rent_date
  FROM client c
  JOIN rental r ON r.client_id = c.client_id
 WHERE r.rent_date >= %(since)s
 GROUP BY c.client_id, client_name
HAVING count(*) >= %(min_rentals)s
 ORDER BY spent DESC, rentals_count DESC
 LIMIT %(limit)s
"""


def top_clients(since: date, min_rentals: int,
                limit: int = 20) -> tuple[list[dict], float]:
    """Клієнти з найбільшою сумою оренд починаючи із заданої дати."""
    return db.fetch_timed(SQL_TOP_CLIENTS, {
        "since": since,
        "min_rentals": min_rentals,
        "limit": limit,
    })


# ---------------------------------------------------------------------
# Запит 5. Незакриті оренди (return_date IS NULL) за моделлю спорядження.
# ---------------------------------------------------------------------
SQL_OPEN_RENTALS = """
SELECT r.rental_id,
       c.last_name || ' ' || c.first_name AS client_name,
       e.model,
       cat.name AS category_name,
       r.rent_date,
       (CURRENT_DATE - r.rent_date) AS days_out
  FROM rental r
  JOIN client    c   ON c.client_id    = r.client_id
  JOIN equipment e   ON e.equipment_id = r.equipment_id
  JOIN category  cat ON cat.category_id = e.category_id
 WHERE r.return_date IS NULL
   AND e.model ILIKE %(model_pattern)s
 ORDER BY days_out DESC
 LIMIT %(limit)s
"""


def open_rentals(model_pattern: str,
                 limit: int = 50) -> tuple[list[dict], float]:
    """Оренди без дати повернення за шаблоном моделі спорядження."""
    return db.fetch_timed(SQL_OPEN_RENTALS, {
        "model_pattern": model_pattern,
        "limit": limit,
    })
