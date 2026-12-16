from src.worker.celery_app import celery_app
from src.uow import UnitOfWork
from src.services.kpi_service import KpiService


@celery_app.task(bind=True, max_retries=3, default_retry_delay=10)
def recalculate_kpi(self, month: str) -> dict:
    try:
        with UnitOfWork() as uow:
            service = KpiService(uow)
            metrics = service.calculate_for_month(month)
            return {k: str(v) for k, v in metrics.items()}
    except Exception as exc:
        raise self.retry(exc=exc)