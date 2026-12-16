import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.database import Base
from src.models.sale import Sale
from src.uow import UnitOfWork


@pytest.fixture
def test_session_factory():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)  # Create all tables
    return sessionmaker(bind=engine)

def test_uow_rollback(test_session_factory):
    uow=UnitOfWork(session_factory=test_session_factory)
    with pytest.raises(RuntimeError):
        with uow:
            uow.sales.add(Sale(
                sale_revenue = 6767.67,
                sale_date = "2024-03-24",
                sale_cost = 1337.00,
                user_id = 2
            ))
            raise RuntimeError("fail")
    with uow:
        assert uow.sales.list_by_month("2026-01") == []

# python -m pytest  tests/test_uow.py