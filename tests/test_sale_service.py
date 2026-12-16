from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest
from pydantic import ValidationError as PydanticValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.database import Base
from src.domain.exceptions import ConflictError, NotFoundError, ValidationError
from src.models import Category, Product, Role, User
from src.schemas.sale import SaleCreate
from src.services.manager_service import ManagerService
from src.services.sale_service import SaleService
from src.uow import UnitOfWork


class FakeSaleRepository:
    def __init__(self):
        self.items = {}
        self.next_id = 1

    def add(self, sale):
        sale.id = self.next_id
        self.items[sale.id] = sale
        self.next_id += 1

    def get(self, sale_id):
        return self.items.get(sale_id)

    def delete(self, sale_id):
        self.items.pop(sale_id, None)

    def list_by_month(self, month):
        return [
            sale
            for sale in self.items.values()
            if sale.sale_date.strftime("%Y-%m") == month
        ]


class FakeUnitOfWork:
    def __init__(self):
        self.sales = FakeSaleRepository()

        users = {1: User(id=1)}
        products = {1: Product(id=1)}

        self.users = SimpleNamespace(get=users.get)
        self.products = SimpleNamespace(get=products.get)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        pass

    def commit(self):
        pass


@pytest.fixture
def sale_data():
    return {
        "sale_date": date(2026, 1, 15),
        "sale_revenue": Decimal("1000.00"),
        "sale_cost": Decimal("600.00"),
        "user_id": 1,
        "product_ids": [1],
    }


# Unit-тесты

def test_create_sale(sale_data):
    uow = FakeUnitOfWork()
    service = SaleService(uow)

    sale = service.create(SaleCreate(**sale_data))

    assert sale.id == 1
    assert sale.sale_revenue == Decimal("1000.00")
    assert uow.sales.get(sale.id).products[0].id == 1


@pytest.mark.parametrize("revenue", [Decimal("0"), Decimal("-1")])
def test_reject_non_positive_revenue(sale_data, revenue):
    sale_data["sale_revenue"] = revenue

    with pytest.raises(PydanticValidationError) as error:
        SaleCreate(**sale_data)

    assert error.value.errors()[0]["loc"] == ("sale_revenue",)


def test_create_sale_with_missing_product(sale_data):
    service = SaleService(FakeUnitOfWork())
    sale_data["product_ids"] = [999]

    with pytest.raises(ValidationError) as error:
        service.create(SaleCreate(**sale_data))

    assert error.value.field == "product_ids"


def test_get_missing_sale():
    service = SaleService(FakeUnitOfWork())

    with pytest.raises(NotFoundError):
        service.get(999)


# Интеграционные тесты

@pytest.fixture
def session_factory():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    try:
        Base.metadata.create_all(engine)
        factory = sessionmaker(bind=engine)

        with factory.begin() as session:
            session.add_all([
                User(
                    id=1,
                    user_name="test_manager",
                    user_email="manager@example.com",
                    password_hash="test-hash",
                    role=Role(role_name="manager"),
                ),
                Product(
                    id=1,
                    product_name="Test product",
                    product_price=Decimal("1000.00"),
                    category=Category(category_name="Test category"),
                ),
            ])

        yield factory
    finally:
        engine.dispose()


def test_create_sale_persists_in_database(session_factory, sale_data):
    writer = SaleService(UnitOfWork(session_factory=session_factory))
    created = writer.create(SaleCreate(**sale_data))

    reader = SaleService(UnitOfWork(session_factory=session_factory))
    saved = reader.get(created.id)

    assert saved.id == created.id
    assert saved.sale_revenue == Decimal("1000.00")
    assert saved.user_id == 1


def test_cannot_delete_manager_with_sales(session_factory, sale_data):
    sale_service = SaleService(UnitOfWork(session_factory=session_factory))
    sale_service.create(SaleCreate(**sale_data))

    manager_service = ManagerService(UnitOfWork(session_factory=session_factory))

    with pytest.raises(ConflictError):
        manager_service.delete(sale_data["user_id"])

    assert manager_service.get(sale_data["user_id"]).id == sale_data["user_id"]