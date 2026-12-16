from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from decimal import Decimal
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from sqlalchemy.engine import Row
from src.models.kpi import Kpi
from src.models.metric_setting import MetricSetting
from src.repositories.base import AbstractRepository
from datetime import date

class SqlKpiRepository(AbstractRepository[Kpi]):

    def __init__(self, session: Session):
        self.session = session

    def add(self, kpi: Kpi) -> None:
        self.session.add(kpi)

    def get(self, kpi_id: int) -> Kpi | None:
        return self.session.get(Kpi, kpi_id)
    
    def delete(self, kpi_id: int) -> None:
        kpi = self.get(kpi_id)
        if kpi:
            self.session.delete(kpi)

    def total_kpis(self) -> int:
        stmt = select(func.count(Kpi.id).label("kpi_counts"))
        return self.session.execute(stmt).scalar() or 0

    def kpi_by_period(self, start: str, end: str) -> list[Row[tuple[str, Decimal, date, date]]]:
        stmt = select(MetricSetting.metric_name, Kpi.kpi_value, Kpi.kpi_start, Kpi.kpi_finish)\
        .join(Kpi, Kpi.metric_id == MetricSetting.id)\
        .where((start <= Kpi.kpi_start), (end >= Kpi.kpi_finish))\
        .order_by(Kpi.kpi_start, Kpi.kpi_finish)
        return list(self.session.execute(stmt).all())

    def kpi_by_value(self, value: Decimal) -> list[Row[tuple[str, Decimal, date, date]]]:
        stmt = select(MetricSetting.metric_name, Kpi.kpi_value, Kpi.kpi_start, Kpi.kpi_finish)\
        .join(Kpi, Kpi.metric_id == MetricSetting.id)\
        .where(Kpi.kpi_value == value)\
        .order_by(Kpi.kpi_start, Kpi.kpi_finish)
        return list(self.session.execute(stmt).all())

    def upsert_monthly(
        self, name: str, formula: str, start: date, finish: date, value: Decimal
    ) -> None:
        dialect = self.session.get_bind().dialect.name
        insert = sqlite_insert if dialect == "sqlite" else pg_insert

        metric = insert(MetricSetting).values(
            metric_name=name,
            metric_formula=formula,
            metric_use=True,
        )
        self.session.execute(
            metric.on_conflict_do_nothing(index_elements=["metric_name"])
        )
        metric_id = self.session.scalar(
            select(MetricSetting.id).where(MetricSetting.metric_name == name)
        )

        kpi = insert(Kpi).values(
            metric_id=metric_id,
            kpi_start=start,
            kpi_finish=finish,
            kpi_value=value,
        )
        self.session.execute(
            kpi.on_conflict_do_update(
                index_elements=["metric_id", "kpi_start", "kpi_finish"],
                set_={"kpi_value": kpi.excluded.kpi_value},
            )
        )