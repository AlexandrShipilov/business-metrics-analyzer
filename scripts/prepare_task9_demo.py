"""Подготовка SQLite-базы для демо задания 9 (одноразовый скрипт)."""
import os
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ["DATABASE_URL"] = "sqlite:///./demo_task9.db"

from sqlalchemy.orm import Session  # noqa: E402

from src.database import Base, engine  # noqa: E402
from src.models import Role, Sale, User  # noqa: E402

if os.path.exists("demo_task9.db"):
    os.remove("demo_task9.db")

Base.metadata.create_all(engine)
with Session(engine) as session:
    session.add(
        User(
            id=1,
            user_name="manager",
            user_email="m@example.com",
            password_hash="hash",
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
    session.commit()
print("База demo_task9.db готова: 1 продажа (выручка 1000, себестоимость 600)")
