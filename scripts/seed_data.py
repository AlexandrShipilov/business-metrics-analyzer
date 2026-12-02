"""Наполнение базы тестовыми данными (Практическое занятие № 5, Задание 6).

Запуск из корня проекта (после `alembic upgrade head`):
    python scripts/seed_data.py

Данные воспроизводимы: при одинаковом SEED и пустых таблицах результат всегда одинаков.
Перед повторным запуском очистите таблицы:  python scripts/reset_db.py
"""
from __future__ import annotations

import calendar
import random
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

# Чтобы работал `python scripts/seed_data.py` (иначе "No module named 'src'")
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:  # src/database.py сам .env не читает — подгружаем здесь
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass

from faker import Faker  # noqa: E402
from sqlalchemy import func, select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from src.database import SessionLocal, engine  # noqa: E402
from src.models import (  # noqa: E402
    Category, Kpi, MetricSetting, Product, Report, Role, Sale, User, sale_content,
)

engine.echo = False  # в database.py echo=True — при сотнях вставок это засоряет вывод

SEED = 42

# Faker.seed() фиксирует только Faker, но не модуль random.
# Поэтому весь "ручной" рандом идёт через собственный генератор rng.
Faker.seed(SEED)
fake = Faker("ru_RU")
fake.unique.clear()
rng = random.Random(SEED)

CENT = Decimal("0.01")
ROLE_NAMES = ["director", "manager", "analyst", "admin"]
ROLE_PLAN = ["director"] + ["manager"] * 5 + ["analyst"] * 3 + ["admin"]
CATEGORY_NAMES = ["Электроника", "Одежда", "Продукты", "Бытовая химия", "Книги"]
SALES_START = date(2026, 1, 1)
SALES_DAYS = 180  # 1 января – 30 июня 2026


def _dec(value) -> Decimal:
    return Decimal(str(value))


def seed_roles(session: Session) -> list[Role]:
    roles = [Role(role_name=name) for name in ROLE_NAMES]
    session.add_all(roles)
    return roles


def seed_categories(session: Session) -> list[Category]:
    categories = [Category(category_name=name) for name in CATEGORY_NAMES]
    session.add_all(categories)
    return categories


def seed_users(session: Session, roles: list[Role], count: int = 10) -> list[User]:
    """Роли раздаются по плану, а не случайно: гарантированно есть менеджеры."""
    by_name = {r.role_name: r for r in roles}
    users = []
    for i in range(count):
        users.append(User(
            user_name=fake.unique.user_name()[:50],
            user_email=fake.unique.email()[:100],
            password_hash=fake.sha256(),
            role=by_name[ROLE_PLAN[i % len(ROLE_PLAN)]],
            # дата задаётся явно (а не server_default=now()), иначе данные не воспроизводимы
            created_date=datetime(2025, 12, 1, tzinfo=timezone.utc)
            + timedelta(days=rng.randint(0, 30), hours=rng.randint(0, 23)),
        ))
    session.add_all(users)
    return users


def seed_products(session: Session, categories: list[Category], count: int = 20) -> list[Product]:
    products = []
    for _ in range(count):
        products.append(Product(
            product_name=fake.unique.catch_phrase()[:100],
            product_price=_dec(round(rng.uniform(100, 10000), 2)).quantize(CENT),
            category=rng.choice(categories),
            description=fake.sentence(nb_words=8),
        ))
    session.add_all(products)
    return products


def seed_metric_settings(session: Session) -> dict[str, MetricSetting]:
    metrics = [
        MetricSetting(metric_name="revenue", metric_formula="SUM(sale_revenue)", metric_use=True),
        MetricSetting(metric_name="profitability",
                      metric_formula="(SUM(sale_revenue) - SUM(sale_cost)) / SUM(sale_revenue) * 100",
                      metric_use=True),
        MetricSetting(metric_name="avg_check", metric_formula="SUM(sale_revenue) / COUNT(sales.id)",
                      metric_use=True),
        MetricSetting(metric_name="conversion", metric_formula="orders / visits * 100",
                      metric_use=False),  # неактивная метрика — для проверки фильтрации
    ]
    session.add_all(metrics)
    return {m.metric_name: m for m in metrics}


def seed_sales(users: list[User], products: list[Product], session: Session,
               count: int = 500) -> list[Sale]:
    """Продажа = 1–4 разных товара (связь N:M через sale_content).

    В схеме нет количества товара, поэтому выручка = сумма цен × размер партии (1–10) × небольшой разброс.
    """
    managers = [u for u in users if u.role.role_name in ("manager", "director")]
    if not managers:
        raise RuntimeError("Нет пользователей с ролью manager/director — продажи не к кому привязать")

    sales = []
    for _ in range(count):
        sale_date = SALES_START + timedelta(days=rng.randint(0, SALES_DAYS))
        items = rng.sample(products, rng.randint(1, 4))  # sample → без дублей в sale_content
        lot = rng.randint(1, 10)
        revenue = (sum(p.product_price for p in items) * lot
                   * _dec(round(rng.uniform(0.9, 1.1), 3))).quantize(CENT)
        cost = (revenue * _dec(round(rng.uniform(0.4, 0.9), 2))).quantize(CENT)  # себестоимость < выручки
        sales.append(Sale(
            sale_date=sale_date,
            sale_revenue=revenue,
            sale_cost=cost,
            user=rng.choice(managers),
            products=items,
        ))
    session.add_all(sales)
    return sales


def seed_kpis(session: Session, sales: list[Sale],
              metrics: dict[str, MetricSetting]) -> dict[tuple[int, int], list[Kpi]]:
    """KPI за каждый месяц считаются из продаж и сохраняются (кэширование по бизнес-правилам)."""
    by_month: dict[tuple[int, int], list[Sale]] = defaultdict(list)
    for s in sales:
        by_month[(s.sale_date.year, s.sale_date.month)].append(s)

    result: dict[tuple[int, int], list[Kpi]] = {}
    for (year, month), items in sorted(by_month.items()):
        revenue = sum(s.sale_revenue for s in items)
        cost = sum(s.sale_cost for s in items)
        values = {
            "revenue": revenue,
            "profitability": (revenue - cost) / revenue * 100 if revenue > 0 else Decimal(0),
            "avg_check": revenue / len(items),
        }
        start = date(year, month, 1)
        finish = date(year, month, calendar.monthrange(year, month)[1])
        result[(year, month)] = [
            Kpi(kpi_start=start, kpi_finish=finish,
                kpi_value=value.quantize(Decimal("0.0001")), metric=metrics[name])
            for name, value in values.items()
        ]
        session.add_all(result[(year, month)])
    return result


def seed_reports(session: Session, users: list[User],
                 kpis_by_month: dict[tuple[int, int], list[Kpi]]) -> list[Report]:
    authors = [u for u in users if u.role.role_name in ("director", "analyst")]
    reports = []
    for (year, month), kpis in kpis_by_month.items():
        reports.append(Report(
            report_type="monthly_kpi",
            report_start=kpis[0].kpi_start,
            report_finish=kpis[0].kpi_finish,
            file_path=f"reports/kpi_{year}-{month:02d}.xlsx",
            user=rng.choice(authors),
            kpis=kpis,  # N:M через report_content
        ))
    session.add_all(reports)
    return reports


def main() -> None:
    session = SessionLocal()
    try:
        if session.scalar(select(func.count()).select_from(Role)):
            sys.exit("База уже содержит данные. Сначала выполните: python scripts/reset_db.py")

        roles = seed_roles(session)
        categories = seed_categories(session)
        users = seed_users(session, roles, count=10)
        products = seed_products(session, categories, count=20)
        metrics = seed_metric_settings(session)
        sales = seed_sales(users, products, session, count=500)
        kpis_by_month = seed_kpis(session, sales, metrics)
        reports = seed_reports(session, users, kpis_by_month)

        session.commit()  # одна транзакция: либо всё, либо ничего; ORM сам расставит порядок вставки по FK

        total = session.scalar(select(func.sum(Sale.sale_revenue)))
        links = session.scalar(select(func.count()).select_from(sale_content))
        print(f"Создано: ролей – {len(roles)}, категорий – {len(categories)}, "
              f"пользователей – {len(users)}, товаров – {len(products)}, метрик – {len(metrics)}, "
              f"продаж – {len(sales)} (позиций в sale_content – {links}), "
              f"KPI – {sum(len(v) for v in kpis_by_month.values())}, отчётов – {len(reports)}")
        print(f"Контрольная сумма выручки (одинакова при каждом запуске): {total}")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
