import re
from calendar import monthrange
from datetime import date
from decimal import Decimal

from src.domain.exceptions import ValidationError
from src.uow import UnitOfWork


CENT = Decimal("0.01")
FORMULAS = {
    "revenue": "SUM(sale_revenue)",
    "cost": "SUM(sale_cost)",
    "profitability": "(SUM(sale_revenue) - SUM(sale_cost)) / SUM(sale_revenue) * 100",
    "avg_check": "SUM(sale_revenue) / COUNT(sales.id)",
}


class KpiService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def calculate_for_month(self, month: str) -> dict[str, Decimal]:
        if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month) or month.startswith("0000"):
            raise ValidationError("Месяц должен быть в формате YYYY-MM", field="month")

        year, number = map(int, month.split("-"))
        start = date(year, number, 1)
        finish = date(year, number, monthrange(year, number)[1])

        with self.uow:
            revenue = self.uow.sales.total_revenue(month)
            cost = self.uow.sales.total_cost(month)
            sales_count = self.uow.sales.total_sales(month)

            profitability = (revenue - cost) / revenue * 100 if revenue else Decimal(0)
            avg_check = revenue / sales_count if sales_count else Decimal(0)
            metrics = {
                "revenue": revenue,
                "cost": cost,
                "profitability": profitability.quantize(CENT),
                "avg_check": avg_check.quantize(CENT),
            }
            for name, value in metrics.items():
                self.uow.kpi.upsert_monthly(name, FORMULAS[name], start, finish, value)
            return metrics