from src.services.kpi_service import KpiService
from src.uow import UnitOfWork
from src.worker.celery_app import celery_app

@celery_app.task(bind=True, max_retries=3, default_retry_delay=10)
def recalculate_kpi(self, month: str) -> dict[str, str]:
    try:
        with UnitOfWork() as uow:
            metrics = KpiService(uow).calculate_for_month(month)
        return {name: str(value) for name, value in metrics.items()}
    except Exception as exc:
        raise self.retry(exc=exc)
