"""Відображення таблиць бази даних на ORM-класи SQLAlchemy 2.x.

Типи даних, первинні та зовнішні ключі, обмеження NOT NULL, UNIQUE і CHECK
описані так, щоб відповідати схемі, створеній у лабораторній роботі № 1
та розширеній у РГР. Зв'язки описані через relationship() у двох напрямках.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import (Boolean, CheckConstraint, Date, ForeignKey, Integer,
                        Numeric, String, UniqueConstraint)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Category(Base):
    """Категорія спорядження. Зв'язок 1:N з equipment."""
    __tablename__ = "category"

    category_id: Mapped[int] = mapped_column(Integer, primary_key=True,
                                             autoincrement=True)
    name: Mapped[str] = mapped_column(String(60), nullable=False, unique=True)
    deposit_amount: Mapped[Decimal] = mapped_column(Numeric(8, 2),
                                                    nullable=False)

    # passive_deletes="all" забороняє SQLAlchemy занулювати зовнішні ключі
    # дочірніх рядків перед вилученням батьківського: рішення ухвалює база
    # даних відповідно до правила ON DELETE RESTRICT, визначеного у схемі.
    equipment: Mapped[list["Equipment"]] = relationship(
        back_populates="category", passive_deletes="all")

    __table_args__ = (
        CheckConstraint("deposit_amount >= 0", name="chk_category_deposit"),
    )

    def __repr__(self) -> str:
        return f"<Category {self.category_id} {self.name!r}>"


class Client(Base):
    """Клієнт пункту прокату. Зв'язок 1:N з rental."""
    __tablename__ = "client"

    client_id: Mapped[int] = mapped_column(Integer, primary_key=True,
                                           autoincrement=True)
    last_name: Mapped[str] = mapped_column(String(50), nullable=False)
    first_name: Mapped[str] = mapped_column(String(50), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    email: Mapped[str | None] = mapped_column(String(80), unique=True)

    rentals: Mapped[list["Rental"]] = relationship(
        back_populates="client", passive_deletes="all")

    @property
    def full_name(self) -> str:
        return f"{self.last_name} {self.first_name}"

    def __repr__(self) -> str:
        return f"<Client {self.client_id} {self.full_name!r}>"


class Equipment(Base):
    """Одиниця інвентарю. N:1 до category, 1:N до rental."""
    __tablename__ = "equipment"

    equipment_id: Mapped[int] = mapped_column(Integer, primary_key=True,
                                              autoincrement=True)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("category.category_id", onupdate="CASCADE",
                   ondelete="RESTRICT"), nullable=False)
    model: Mapped[str] = mapped_column(String(80), nullable=False)
    serial_number: Mapped[str] = mapped_column(String(30), nullable=False,
                                               unique=True)
    price_per_day: Mapped[Decimal] = mapped_column(Numeric(8, 2),
                                                   nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, nullable=False,
                                               default=True)

    category: Mapped["Category"] = relationship(back_populates="equipment")
    rentals: Mapped[list["Rental"]] = relationship(
        back_populates="equipment", passive_deletes="all")

    __table_args__ = (
        CheckConstraint("price_per_day > 0", name="chk_equipment_price"),
    )

    def __repr__(self) -> str:
        return f"<Equipment {self.equipment_id} {self.model!r}>"


class Rental(Base):
    """Факт оренди. Розв'язує зв'язок M:N між client та equipment."""
    __tablename__ = "rental"

    rental_id: Mapped[int] = mapped_column(Integer, primary_key=True,
                                           autoincrement=True)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("client.client_id", onupdate="CASCADE",
                   ondelete="RESTRICT"), nullable=False)
    equipment_id: Mapped[int] = mapped_column(
        ForeignKey("equipment.equipment_id", onupdate="CASCADE",
                   ondelete="RESTRICT"), nullable=False)
    rent_date: Mapped[date] = mapped_column(Date, nullable=False)
    return_date: Mapped[date | None] = mapped_column(Date)
    total_cost: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))

    client: Mapped["Client"] = relationship(back_populates="rentals")
    equipment: Mapped["Equipment"] = relationship(back_populates="rentals")

    __table_args__ = (
        UniqueConstraint("client_id", "equipment_id", "rent_date",
                         name="uq_rental_client_equipment_date"),
        CheckConstraint("total_cost IS NULL OR total_cost >= 0",
                        name="chk_rental_cost"),
        CheckConstraint("return_date IS NULL OR return_date >= rent_date",
                        name="chk_rental_dates"),
    )

    def __repr__(self) -> str:
        return f"<Rental {self.rental_id} client={self.client_id}>"
