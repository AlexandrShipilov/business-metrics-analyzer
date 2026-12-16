from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from src.database import Base
from src.models import Kpi, MetricSetting, Role, Sale, User
from src.services.kpi_service import KpiService
from src.uow import UnitOfWork


@pytest.fixture
def database():
    engine = create_engine("sqlite:///:memory:")
    try:
        Base.metadata.create_all(engine)
        factory = sessionmaker(bind=engine)
        with factory.begin() as session:
            session.add(
                User(
                    id=1,
                    user_name="manager",
                    user_email="manager@example.com",
                    password_hash="test-hash",
                    role=Role(role_name="manager"),
                )
            )
        yield factory
    finally:
        engine.dispose()


def add_sale(database, revenue, cost):
    with database.begin() as session:
        session.add(
            Sale(
                sale_date=date(2026, 1, 15),
                user_id=1,
                sale_revenue=Decimal(revenue),
                sale_cost=Decimal(cost),
            )
        )


def test_calculate_kpi(database):
    add_sale(database, "1000", "600")
    add_sale(database, "500", "300")
    service = KpiService(UnitOfWork(session_factory=database))

    assert service.calculate_for_month("2026-01") == {
        "revenue": Decimal("1500.00"),
        "cost": Decimal("900.00"),
        "profitability": Decimal("40.00"),
        "avg_check": Decimal("750.00"),
    }


def test_kpi_zero_revenue(database):
    service = KpiService(UnitOfWork(session_factory=database))

    result = service.calculate_for_month("2026-02")

    assert result["profitability"] == Decimal("0.00")
    assert result["avg_check"] == Decimal("0.00")


def test_recalculation_updates_kpi_without_duplicates(database):
    add_sale(database, "1000", "600")
    service = KpiService(UnitOfWork(session_factory=database))
    service.calculate_for_month("2026-01")

    add_sale(database, "500", "300")
    service.calculate_for_month("2026-01")

    with database() as session:
        rows = session.execute(
            select(MetricSetting.metric_name, Kpi.kpi_value)
            .join(Kpi, Kpi.metric_id == MetricSetting.id)
        ).all()

    assert len(rows) == 4
    assert dict(rows)["revenue"] == Decimal("1500.0000")