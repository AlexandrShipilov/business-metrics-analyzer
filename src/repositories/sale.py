from decimal import Decimal
from sqlalchemy import select, func, extract
from sqlalchemy.orm import Session
from src.models import Sale
from src.repositories.base import AbstractRepository


class SqlSaleRepository(AbstractRepository[Sale]):

    def __init__(self, session: Session):
        self.session = session

    def add(self, sale: Sale) -> None:
        self.session.add(sale)

    def get(self, sale_id: int) -> Sale | None:
        return self.session.get(Sale, sale_id)
    
    def delete(self, sale_id: int) -> None:
        sale = self.get(sale_id)
        if sale:
            self.session.delete(sale)

    def _month_filter(self, year_month: str):
        year, month = map(int, year_month.split("-"))
        return (
            extract("year", Sale.sale_date) == year,
            extract("month", Sale.sale_date) == month,
        )

    def list_by_month(self, year_month: str) -> list[Sale]:
        year, month = map(int, year_month.split("-"))  # "2026-01" -> 2026, 1
        stmt = select(Sale).where(*self._month_filter(year_month)).order_by(Sale.sale_date)
        return list(self.session.scalars(stmt).all())

    def list_by_user(self, user_id: int) -> list[Sale]:
        stmt = select(Sale).where(Sale.user_id == user_id).order_by(Sale.sale_date)
        return list(self.session.scalars(stmt).all())
    
    def total_revenue(self, year_month: str) -> Decimal:
        stmt = select(func.sum(Sale.sale_revenue)).where(*self._month_filter(year_month))
        return self.session.execute(stmt).scalar() or Decimal("0.00")
    
    def total_cost(self, year_month: str) -> Decimal:
        stmt = select(func.sum(Sale.sale_cost)).where(*self._month_filter(year_month))
        return self.session.execute(stmt).scalar() or Decimal("0.00")
    
    def total_sales(self, year_month: str) -> int:
        stmt = select(func.count(Sale.id).label("sale_counts")).where(*self._month_filter(year_month))
        return self.session.execute(stmt).scalar() or 0
