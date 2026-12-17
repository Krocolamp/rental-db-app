"""Керування сценаріями роботи застосунку (компонент Controller).

Controller зв'язує View і Model: отримує введення через View, викликає
функції Model і передає результат назад у View. SQL тут відсутній,
безпосереднього звернення до бази даних немає.
"""
from __future__ import annotations

import sys
from datetime import date
from decimal import Decimal

from model import db, entities, generator, search
from model.errors import ModelError
from view import console as ui

# =====================================================================
# Допоміжне
# =====================================================================

def _run(action, *args, **kwargs):
    """Викликати операцію Model і показати помилку в зрозумілому вигляді."""
    try:
        return action(*args, **kwargs)
    except ModelError as exc:
        ui.error(str(exc))
        return None


# =====================================================================
# CRUD: category
# =====================================================================

def menu_category() -> None:
    while True:
        choice = ui.menu("Категорії спорядження", [
            ("1", "Переглянути список"),
            ("2", "Додати категорію"),
            ("3", "Редагувати категорію"),
            ("4", "Вилучити категорію"),
            ("0", "Назад"),
        ])
        if choice == "1":
            rows = _run(entities.list_categories, 30, 0)
            if rows is not None:
                ui.table(rows, ["category_id", "name", "deposit_amount"])
            ui.pause()
        elif choice == "2":
            name = ui.ask_text("Назва категорії")
            deposit = ui.ask_decimal("Розмір застави", minimum=Decimal("0"))
            new_id = _run(entities.create_category, name, deposit)
            if new_id:
                ui.success(f"Створено категорію з ідентифікатором {new_id}.")
            ui.pause()
        elif choice == "3":
            cid = ui.ask_int("Ідентифікатор категорії", minimum=1)
            current = _run(entities.get_category, cid)
            if not current:
                ui.error("Категорію з таким ідентифікатором не знайдено.")
                ui.pause()
                continue
            name = ui.ask_text("Назва", default=current["name"])
            deposit = ui.ask_decimal("Застава",
                                     default=current["deposit_amount"])
            if _run(entities.update_category, cid, name, deposit):
                ui.success("Категорію оновлено.")
            ui.pause()
        elif choice == "4":
            cid = ui.ask_int("Ідентифікатор категорії", minimum=1)
            if ui.confirm("Вилучити категорію?"):
                result = _run(entities.delete_category, cid)
                if result:
                    ui.success("Категорію вилучено.")
                elif result is False:
                    ui.error("Категорію з таким ідентифікатором не знайдено.")
            ui.pause()
        elif choice == "0":
            return


# =====================================================================
# CRUD: client
# =====================================================================

def menu_client() -> None:
    while True:
        choice = ui.menu("Клієнти", [
            ("1", "Переглянути список"),
            ("2", "Додати клієнта"),
            ("3", "Редагувати клієнта"),
            ("4", "Вилучити клієнта"),
            ("0", "Назад"),
        ])
        if choice == "1":
            rows = _run(entities.list_clients, 30, 0)
            if rows is not None:
                ui.table(rows, ["client_id", "last_name", "first_name",
                                "phone", "email"])
            ui.pause()
        elif choice == "2":
            last = ui.ask_text("Прізвище")
            first = ui.ask_text("Ім'я")
            phone = ui.ask_text("Телефон")
            email = ui.ask_optional_text("Електронна пошта")
            new_id = _run(entities.create_client, last, first, phone, email)
            if new_id:
                ui.success(f"Створено клієнта з ідентифікатором {new_id}.")
            ui.pause()
        elif choice == "3":
            cid = ui.ask_int("Ідентифікатор клієнта", minimum=1)
            current = _run(entities.get_client, cid)
            if not current:
                ui.error("Клієнта з таким ідентифікатором не знайдено.")
                ui.pause()
                continue
            last = ui.ask_text("Прізвище", default=current["last_name"])
            first = ui.ask_text("Ім'я", default=current["first_name"])
            phone = ui.ask_text("Телефон", default=current["phone"])
            email = ui.ask_text("Пошта", allow_empty=True,
                                default=current["email"] or "")
            if _run(entities.update_client, cid, last, first, phone,
                    email or None):
                ui.success("Дані клієнта оновлено.")
            ui.pause()
        elif choice == "4":
            cid = ui.ask_int("Ідентифікатор клієнта", minimum=1)
            if ui.confirm("Вилучити клієнта?"):
                result = _run(entities.delete_client, cid)
                if result:
                    ui.success("Клієнта вилучено.")
                elif result is False:
                    ui.error("Клієнта з таким ідентифікатором не знайдено.")
            ui.pause()
        elif choice == "0":
            return


# =====================================================================
# CRUD: equipment
# =====================================================================

def menu_equipment() -> None:
    while True:
        choice = ui.menu("Спорядження", [
            ("1", "Переглянути список"),
            ("2", "Додати одиницю"),
            ("3", "Редагувати одиницю"),
            ("4", "Вилучити одиницю"),
            ("0", "Назад"),
        ])
        if choice == "1":
            rows = _run(entities.list_equipment, 30, 0)
            if rows is not None:
                ui.table(rows, ["equipment_id", "category_name", "model",
                                "serial_number", "price_per_day",
                                "is_available"])
            ui.pause()
        elif choice == "2":
            cat = ui.ask_int("Ідентифікатор категорії", minimum=1)
            model = ui.ask_text("Модель")
            serial = ui.ask_text("Інвентарний номер")
            price = ui.ask_decimal("Вартість за добу",
                                   minimum=Decimal("0.01"))
            avail = ui.ask_bool("Доступна для видачі?", default=True)
            new_id = _run(entities.create_equipment, cat, model, serial,
                          price, avail)
            if new_id:
                ui.success(f"Створено одиницю з ідентифікатором {new_id}.")
            ui.pause()
        elif choice == "3":
            eid = ui.ask_int("Ідентифікатор одиниці", minimum=1)
            current = _run(entities.get_equipment, eid)
            if not current:
                ui.error("Одиницю з таким ідентифікатором не знайдено.")
                ui.pause()
                continue
            cat = ui.ask_int("Категорія", default=current["category_id"])
            model = ui.ask_text("Модель", default=current["model"])
            serial = ui.ask_text("Інвентарний номер",
                                 default=current["serial_number"])
            price = ui.ask_decimal("Вартість за добу",
                                   default=current["price_per_day"])
            avail = ui.ask_bool("Доступна для видачі?",
                                default=current["is_available"])
            if _run(entities.update_equipment, eid, cat, model, serial,
                    price, avail):
                ui.success("Дані оновлено.")
            ui.pause()
        elif choice == "4":
            eid = ui.ask_int("Ідентифікатор одиниці", minimum=1)
            if ui.confirm("Вилучити одиницю спорядження?"):
                result = _run(entities.delete_equipment, eid)
                if result:
                    ui.success("Одиницю вилучено.")
                elif result is False:
                    ui.error("Одиницю з таким ідентифікатором не знайдено.")
            ui.pause()
        elif choice == "0":
            return


# =====================================================================
# CRUD: rental
# =====================================================================

def menu_rental() -> None:
    while True:
        choice = ui.menu("Оренди", [
            ("1", "Переглянути список"),
            ("2", "Оформити оренду"),
            ("3", "Редагувати оренду"),
            ("4", "Вилучити оренду"),
            ("0", "Назад"),
        ])
        if choice == "1":
            rows = _run(entities.list_rentals, 30, 0)
            if rows is not None:
                ui.table(rows, ["rental_id", "client_name", "model",
                                "rent_date", "return_date", "total_cost"])
            ui.pause()
        elif choice == "2":
            cid = ui.ask_int("Ідентифікатор клієнта", minimum=1)
            eid = ui.ask_int("Ідентифікатор спорядження", minimum=1)
            rdate = ui.ask_date("Дата видачі", default=date.today())
            ret = ui.ask_optional_date("Дата повернення")
            cost = None
            if ret is not None:
                cost = ui.ask_decimal("Підсумкова вартість",
                                      minimum=Decimal("0"))
            new_id = _run(entities.create_rental, cid, eid, rdate, ret, cost)
            if new_id:
                ui.success(f"Оформлено оренду з ідентифікатором {new_id}.")
            ui.pause()
        elif choice == "3":
            rid = ui.ask_int("Ідентифікатор оренди", minimum=1)
            current = _run(entities.get_rental, rid)
            if not current:
                ui.error("Оренду з таким ідентифікатором не знайдено.")
                ui.pause()
                continue
            cid = ui.ask_int("Клієнт", default=current["client_id"])
            eid = ui.ask_int("Спорядження", default=current["equipment_id"])
            rdate = ui.ask_date("Дата видачі", default=current["rent_date"])
            ret = ui.ask_optional_date("Дата повернення")
            cost = None
            if ret is not None:
                cost = ui.ask_decimal("Підсумкова вартість",
                                      minimum=Decimal("0"))
            if _run(entities.update_rental, rid, cid, eid, rdate, ret, cost):
                ui.success("Оренду оновлено.")
            ui.pause()
        elif choice == "4":
            rid = ui.ask_int("Ідентифікатор оренди", minimum=1)
            if ui.confirm("Вилучити запис оренди?"):
                result = _run(entities.delete_rental, rid)
                if result:
                    ui.success("Запис вилучено.")
                elif result is False:
                    ui.error("Оренду з таким ідентифікатором не знайдено.")
            ui.pause()
        elif choice == "0":
            return


# =====================================================================
# Генерація даних
# =====================================================================

def menu_generate() -> None:
    while True:
        choice = ui.menu("Генерація тестових даних (SQL PostgreSQL)", [
            ("1", "Заповнити всі таблиці"),
            ("2", "Згенерувати записи в окрему таблицю"),
            ("3", "Оновити статистику планувальника (ANALYZE)"),
            ("4", "Очистити всі таблиці"),
            ("0", "Назад"),
        ])
        if choice == "1":
            ui.info("Рекомендовано: 20 категорій, 2000 клієнтів, "
                    "300 одиниць спорядження, 100000 оренд.")
            cats = ui.ask_int("Кількість категорій", minimum=0, default=20)
            cls = ui.ask_int("Кількість клієнтів", minimum=0, default=2000)
            eqs = ui.ask_int("Кількість одиниць спорядження", minimum=0,
                             default=300)
            rns = ui.ask_int("Кількість оренд", minimum=0, default=100000)
            report = _run(generator.generate_all, cats, cls, eqs, rns)
            if report is not None:
                ui.table(report, ["table", "requested", "inserted", "ms"])
                _run(generator.analyze)
                ui.success("Статистику планувальника оновлено (ANALYZE).")
            ui.pause()
        elif choice == "2":
            ui.info("Доступні таблиці: category, client, equipment, rental")
            table = ui.ask_text("Таблиця")
            count = ui.ask_int("Кількість записів", minimum=1)
            result = _run(generator.generate, table, count)
            if result:
                inserted, ms = result
                ui.success(f"Вставлено рядків: {inserted}. "
                           f"Час: {ms:.2f} мс.")
            ui.pause()
        elif choice == "3":
            if _run(generator.analyze) is not None:
                ui.success("Статистику оновлено.")
            ui.pause()
        elif choice == "4":
            if ui.confirm("Вилучити ВСІ дані з усіх таблиць?"):
                if _run(generator.truncate_all) is not None:
                    ui.success("Таблиці очищено.")
            ui.pause()
        elif choice == "0":
            return


# =====================================================================
# Пошук
# =====================================================================

def menu_search() -> None:
    while True:
        choice = ui.menu("Параметризований пошук", [
            ("1", "Оренди за прізвищем клієнта та періодом"),
            ("2", "Спорядження за категорією, ціною та доступністю"),
            ("3", "Виручка за категоріями (GROUP BY / HAVING)"),
            ("4", "Найактивніші клієнти за період"),
            ("5", "Незакриті оренди за моделлю"),
            ("0", "Назад"),
        ])
        if choice == "1":
            pattern = ui.ask_text("Шаблон прізвища (наприклад, Ко%)")
            d1 = ui.ask_date("Дата видачі від", default=date(2024, 1, 1))
            d2 = ui.ask_date("Дата видачі до", default=date.today())
            result = _run(search.search_rentals_by_client, pattern, d1, d2)
            if result:
                rows, ms = result
                ui.table(rows, ["rental_id", "client_name", "model",
                                "rent_date", "return_date", "total_cost"])
                ui.timing(ms)
            ui.pause()
        elif choice == "2":
            cat = ui.ask_text("Шаблон назви категорії (наприклад, Вело%)")
            p1 = ui.ask_decimal("Ціна за добу від", default=Decimal("0"))
            p2 = ui.ask_decimal("Ціна за добу до", default=Decimal("10000"))
            avail = ui.ask_bool("Лише доступні?", default=True)
            result = _run(search.search_equipment, cat, p1, p2, avail)
            if result:
                rows, ms = result
                ui.table(rows, ["equipment_id", "category_name", "model",
                                "serial_number", "price_per_day",
                                "is_available"])
                ui.timing(ms)
            ui.pause()
        elif choice == "3":
            d1 = ui.ask_date("Період від", default=date(2024, 1, 1))
            d2 = ui.ask_date("Період до", default=date.today())
            minrev = ui.ask_decimal("Мінімальна виручка",
                                    default=Decimal("0"))
            result = _run(search.revenue_by_category, d1, d2, minrev)
            if result:
                rows, ms = result
                ui.table(rows, ["category_name", "rentals_count",
                                "clients_count", "avg_cost",
                                "total_revenue"])
                ui.timing(ms)
            ui.pause()
        elif choice == "4":
            since = ui.ask_date("Починаючи з дати", default=date(2024, 1, 1))
            minr = ui.ask_int("Мінімальна кількість оренд", minimum=1,
                              default=2)
            result = _run(search.top_clients, since, minr)
            if result:
                rows, ms = result
                ui.table(rows, ["client_id", "client_name", "rentals_count",
                                "spent", "last_rent_date"])
                ui.timing(ms)
            ui.pause()
        elif choice == "5":
            pattern = ui.ask_text("Шаблон моделі (наприклад, Trek%)")
            result = _run(search.open_rentals, pattern)
            if result:
                rows, ms = result
                ui.table(rows, ["rental_id", "client_name", "model",
                                "category_name", "rent_date", "days_out"])
                ui.timing(ms)
            ui.pause()
        elif choice == "0":
            return


# =====================================================================
# Головне меню
# =====================================================================

def menu_main() -> None:
    while True:
        choice = ui.menu("Застосунок обліку прокату спортивного спорядження", [
            ("1", "Категорії"),
            ("2", "Клієнти"),
            ("3", "Спорядження"),
            ("4", "Оренди"),
            ("5", "Пошук"),
            ("6", "Генерація тестових даних"),
            ("7", "Стан бази даних"),
            ("0", "Вихід"),
        ])
        if choice == "1":
            menu_category()
        elif choice == "2":
            menu_client()
        elif choice == "3":
            menu_equipment()
        elif choice == "4":
            menu_rental()
        elif choice == "5":
            menu_search()
        elif choice == "6":
            menu_generate()
        elif choice == "7":
            stats = _run(entities.table_stats)
            if stats is not None:
                ui.table(stats, ["table", "rows"])
            version = _run(db.server_version)
            if version:
                ui.info(f"\nСервер: {version.split(',')[0]}")
            ui.pause()
        elif choice == "0":
            return
        else:
            ui.error("Невідомий пункт меню.")
            ui.pause()


def run() -> int:
    from config import settings
    ui.header("РГР з дисципліни «Бази даних та засоби управління»")
    ui.info(f"Підключення: {settings.describe()}")
    try:
        db.connect()
    except ModelError as exc:
        ui.error(str(exc))
        return 1
    ui.success("З'єднання з PostgreSQL встановлено.")
    try:
        menu_main()
    except KeyboardInterrupt:
        ui.info("\nРоботу перервано користувачем.")
    finally:
        db.close()
    ui.info("Завершення роботи.")
    return 0
