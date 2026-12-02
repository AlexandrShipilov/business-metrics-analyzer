"""Краткие тесты запросов из src/queries.py на in-memory SQLite."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from src.database import Base
from src.models import (
    Category,
    Kpi,
    MetricSetting,
    Product,
    Role,
    Sale,
    User,
)
from src.queries import (
    get_average_check,
    get_kpi_values,
    get_sales_count_by_categories,
    get_revenue_by_managers,
    get_sales_by_period,
    get_top_products,
    get_total_revenue,
)


@pytest.fixture()
def session() -> Session:
    """Создаёт in-memory БД и наполняет её минимальным набором данных."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        role = Role(role_name="manager")
        user = User(
            user_name="ivan",
            user_email="ivan@example.com",
            password_hash="hash",
            role=role,
        )
        category = Category(category_name="Электроника")
        product_a = Product(
            product_name="Телефон", product_price=Decimal("100.00"), category=category
        )
        product_b = Product(
            product_name="Ноутбук", product_price=Decimal("200.00"), category=category
        )

        sale_jan = Sale(
            sale_revenue=Decimal("300.00"),
            sale_date=date(2026, 1, 15),
            sale_cost=Decimal("150.00"),
            user=user,
            products=[product_a, product_b],
        )
        sale_feb = Sale(
            sale_revenue=Decimal("500.00"),
            sale_date=date(2026, 2, 10),
            sale_cost=Decimal("250.00"),
            user=user,
            products=[product_a],
        )

        metric_on = MetricSetting(
            metric_name="revenue", metric_formula="sum(sales)", metric_use=True
        )
        metric_off = MetricSetting(
            metric_name="conversion", metric_formula="orders / visits", metric_use=False
        )
        kpi = Kpi(
            kpi_start=date(2026, 1, 1),
            kpi_finish=date(2026, 1, 31),
            kpi_value=Decimal("300.0000"),
            metric=metric_on,
        )
        kpi_off = Kpi(
            kpi_start=date(2026, 1, 1),
            kpi_finish=date(2026, 1, 31),
            kpi_value=Decimal("0.5000"),
            metric=metric_off,
        )

        session.add_all([sale_jan, sale_feb, kpi, kpi_off])
        session.commit()
        yield session


def test_get_sales_by_period(session: Session) -> None:
    sales = get_sales_by_period(session, date(2026, 1, 1), date(2026, 1, 31))
    assert len(sales) == 1
    assert sales[0].sale_revenue == Decimal("300.00")


def test_get_total_revenue(session: Session) -> None:
    assert get_total_revenue(session, date(2026, 1, 1), date(2026, 2, 28)) == Decimal("800")


def test_get_total_revenue_empty_period(session: Session) -> None:
    assert get_total_revenue(session, date(2026, 3, 1), date(2026, 3, 31)) == 0


def test_get_average_check(session: Session) -> None:
    assert get_average_check(session, date(2026, 1, 1), date(2026, 2, 28)) == Decimal("400")


def test_get_revenue_by_managers(session: Session) -> None:
    rows = get_revenue_by_managers(session, date(2026, 1, 1), date(2026, 2, 28))
    assert rows == [("ivan", Decimal("800"))]


def test_get_sales_count_by_categories(session: Session) -> None:
    rows = get_sales_count_by_categories(session, date(2026, 1, 1), date(2026, 2, 28))
    assert rows == [("Электроника", 2)]


def test_get_top_products(session: Session) -> None:
    rows = get_top_products(session, date(2026, 1, 1), date(2026, 2, 28), limit=2)
    assert rows == [("Телефон", 2), ("Ноутбук", 1)]


def test_get_kpi_values(session: Session) -> None:
    rows = get_kpi_values(session, date(2026, 1, 1), date(2026, 1, 31))
    assert len(rows) == 1
    assert rows[0][0] == "revenue"
    assert rows[0][1] == Decimal("300")


def test_get_kpi_values_outside_period(session: Session) -> None:
    assert get_kpi_values(session, date(2026, 5, 1), date(2026, 5, 31)) == []
