"""ORM-реалізація компонента Model (лабораторна робота № 2).

Пакет повторює структуру та інтерфейс SQL-реалізації `model`:
модулі db, entities, search, generator та errors мають ті самі
назви функцій, параметри й типи повернених значень.
"""
from model_orm import db, entities, errors, generator, search  # noqa: F401

__all__ = ["db", "entities", "errors", "generator", "search"]
