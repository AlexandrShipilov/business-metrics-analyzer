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