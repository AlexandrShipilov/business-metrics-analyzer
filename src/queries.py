"""Запросы к базе данных через select() и Session.execute().

Каждая функция принимает открытую сессию SQLAlchemy и параметры фильтрации,
а возвращает результат выполнения запроса.
"""

from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.models import Category, Kpi, MetricSetting, Product, Sale, User, sale_content


def get_sales_by_period(session: Session, start: date, finish: date) -> list[Sale]:
    """Возвращает все продажи за указанный период, отсортированные по дате."""
    stmt = (
        select(Sale)
        .where(Sale.sale_date.between(start, finish))
        .order_by(Sale.sale_date)
    )
    return list(session.execute(stmt).scalars().all())


def get_total_revenue(session: Session, start: date, finish: date) -> Decimal:
    """Возвращает суммарную выручку за период (0, если продаж не было)."""
    stmt = select(func.coalesce(func.sum(Sale.sale_revenue), 0)).where(
        Sale.sale_date.between(start, finish)
    )
    return session.execute(stmt).scalar_one()


def get_average_check(session: Session, start: date, finish: date) -> Decimal | None:
    """Возвращает средний чек за период (None, если продаж не было)."""
    stmt = select(func.avg(Sale.sale_revenue)).where(
        Sale.sale_date.between(start, finish)
    )
    return session.execute(stmt).scalar_one()


def get_revenue_by_managers(
    session: Session, start: date, finish: date
) -> list[tuple[str, Decimal]]:
    """Возвращает выручку по каждому менеджеру за период (по убыванию)."""
    stmt = (
        select(User.user_name, func.sum(Sale.sale_revenue).label("total_revenue"))
        .join(Sale, Sale.user_id == User.id)
        .where(Sale.sale_date.between(start, finish))
        .group_by(User.id, User.user_name)
        .order_by(func.sum(Sale.sale_revenue).desc())
    )
    return [(row.user_name, row.total_revenue) for row in session.execute(stmt)]


def get_sales_count_by_categories(
    session: Session, start: date, finish: date
) -> list[tuple[str, int]]:
    """Возвращает число продаж, в которых встречаются товары категории."""
    stmt = (
        select(
            Category.category_name,
            func.count(func.distinct(Sale.id)).label("sales_count"),
        )
        .select_from(Sale)
        .join(sale_content, sale_content.c.sale_id == Sale.id)
        .join(Product, Product.id == sale_content.c.product_id)
        .join(Category, Category.id == Product.category_id)
        .where(Sale.sale_date.between(start, finish))
        .group_by(Category.id, Category.category_name)
        .order_by(func.count(func.distinct(Sale.id)).desc())
    )
    return [(row.category_name, row.sales_count) for row in session.execute(stmt)]


def get_top_products(
    session: Session, start: date, finish: date, limit: int = 5
) -> list[tuple[str, int]]:
    """Возвращает топ товаров по числу продаж за период."""
    stmt = (
        select(
            Product.product_name,
            func.count(Sale.id).label("sales_count"),
        )
        .select_from(Sale)
        .join(sale_content, sale_content.c.sale_id == Sale.id)
        .join(Product, Product.id == sale_content.c.product_id)
        .where(Sale.sale_date.between(start, finish))
        .group_by(Product.id, Product.product_name)
        .order_by(func.count(Sale.id).desc())
        .limit(limit)
    )
    return [(row.product_name, row.sales_count) for row in session.execute(stmt)]


def get_kpi_values(
    session: Session, start: date, finish: date
) -> list[tuple[str, Decimal, date, date]]:
    """Возвращает значения активных KPI, периоды которых пересекаются с заданным."""
    stmt = (
        select(
            MetricSetting.metric_name,
            Kpi.kpi_value,
            Kpi.kpi_start,
            Kpi.kpi_finish,
        )
        .join(Kpi, Kpi.metric_id == MetricSetting.id)
        .where(
            MetricSetting.metric_use.is_(True),
            Kpi.kpi_start <= finish,
            Kpi.kpi_finish >= start,
        )
        .order_by(MetricSetting.metric_name)
    )
    return [
        (row.metric_name, row.kpi_value, row.kpi_start, row.kpi_finish)
        for row in session.execute(stmt)
    ]
