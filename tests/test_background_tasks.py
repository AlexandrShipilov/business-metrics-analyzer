from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import src.api.main as main
from src.database import Base
from src.models import Kpi, MetricSetting, Role, Sale, User


@pytest.fixture
def env(monkeypatch):
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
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
        session.add(
            Sale(
                sale_date=date(2026, 1, 15),
                user_id=1,
                sale_revenue=Decimal("1000"),
                sale_cost=Decimal("600"),
            )
        )
    original_uow = main.UnitOfWork
    monkeypatch.setattr(
        main, "UnitOfWork", lambda: original_uow(session_factory=factory)
    )
    main._recalc_statuses.clear()
    with TestClient(main.app) as client:
        yield client, factory
    engine.dispose()


def test_recalculate_accepted_and_done(env):
    client, _ = env

    response = client.post("/kpi/recalculate/2026-01")

    assert response.status_code == 200
    assert response.json() == {"status": "accepted", "month": "2026-01"}
    status = client.get("/kpi/recalculate/2026-01/status").json()
    assert status == {"month": "2026-01", "status": "done"}


def test_recalculate_writes_kpi_to_db(env):
    client, factory = env

    client.post("/kpi/recalculate/2026-01")

    with factory() as session:
        rows = session.execute(
            select(MetricSetting.metric_name, Kpi.kpi_value)
            .join(Kpi, Kpi.metric_id == MetricSetting.id)
        ).all()

    metrics = dict(rows)
    assert metrics["revenue"] == Decimal("1000.0000")
    assert metrics["cost"] == Decimal("600.0000")
    assert metrics["profitability"] == Decimal("40.00")
    assert metrics["avg_check"] == Decimal("1000.00")


def test_recalculate_unknown_month_status(env):
    client, _ = env

    response = client.get("/kpi/recalculate/2026-03/status")

    assert response.json() == {"month": "2026-03", "status": "unknown"}


def test_recalculate_invalid_month_rejected(env):
    client, _ = env

    response = client.post("/kpi/recalculate/2026-13")

    assert response.status_code == 422
    assert "month" in response.json()["detail"] or response.json()["field"] == "month"
