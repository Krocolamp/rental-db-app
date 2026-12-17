"""Точка входу застосунку з ORM-реалізацією компонента Model.

Лабораторна робота № 2, варіант 12
Студент: Олійник Роман, група КВ-41

Компоненти View і Controller не змінювалися. Підміна реалізації
виконується до їх імпорту: пакет `model_orm` реєструється в
sys.modules під іменем `model`, тому інструкції виду
`from model import entities` у Controller звертаються до ORM-версії.
Це і є практична перевірка того, що інтерфейс Model збережено.
"""
import sys

import model_orm

sys.modules["model"] = model_orm
for _name in ("db", "entities", "search", "generator", "errors"):
    sys.modules[f"model.{_name}"] = getattr(model_orm, _name)

from controller.app import run  # noqa: E402  (імпорт після підміни)

if __name__ == "__main__":
    print("[Реалізація Model: SQLAlchemy ORM]")
    sys.exit(run())
