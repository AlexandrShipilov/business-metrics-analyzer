import logging
import re

from fastapi import BackgroundTasks, Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_fixed,
)
from src.domain.exceptions import ConflictError, NotFoundError, ValidationError
from src.schemas.sale import SaleCreate, SaleRead, SaleUpdate
from src.services.kpi_service import KpiService
from src.services.sale_service import SaleService
from src.uow import UnitOfWork

logger = logging.getLogger(__name__)

app = FastAPI()

MONTH_PATTERN = re.compile(r"[0-9]{4}-(0[1-9]|1[0-2])")

_recalc_statuses: dict[str, str] = {}

def get_sale_service() -> SaleService:
    return SaleService(UnitOfWork())

@app.exception_handler(NotFoundError)
async def not_found_handler(request: Request, exc: NotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})

@app.exception_handler(ValidationError)
async def validation_handler(request: Request, exc: ValidationError):
    return JSONResponse(
        status_code=422,
        content={"detail": str(exc), "field": exc.field},)

@app.exception_handler(ConflictError)
async def conflict_handler(request: Request, exc: ConflictError):
    return JSONResponse(status_code=409, content={"detail": str(exc)})

@app.post("/sales", response_model=SaleRead, status_code=201)
def create_sale(
    data: SaleCreate,
    service: SaleService = Depends(get_sale_service),):
    return service.create(data)

@app.get("/sales", response_model=list[SaleRead])
def list_sales(
    month: str,
    service: SaleService = Depends(get_sale_service),):
    return service.list_by_month(month)

@app.get("/sales/{sale_id}", response_model=SaleRead)
def get_sale(
    sale_id: int,
    service: SaleService = Depends(get_sale_service),):
    return service.get(sale_id)

@app.put("/sales/{sale_id}", response_model=SaleRead)
def update_sale(
    sale_id: int,
    data: SaleUpdate,
    service: SaleService = Depends(get_sale_service),):
    return service.update(sale_id, data)

@app.delete("/sales/{sale_id}", status_code=204)
def delete_sale(
    sale_id: int,
    service: SaleService = Depends(get_sale_service),):
    service.delete(sale_id)

@retry(
    stop=stop_after_attempt(3),
    wait=wait_fixed(0.5),
    retry=retry_if_exception_type(OperationalError),
    reraise=True,
)
def _recalculate_with_retry(month: str) -> None:
    with UnitOfWork() as uow:
        KpiService(uow).calculate_for_month(month)

def _recalculate(month: str) -> None:
    try:
        _recalculate_with_retry(month)
    except Exception:
        _recalc_statuses[month] = "failed"
        logger.exception("Пересчёт KPI за %s завершился ошибкой", month)
    else:
        _recalc_statuses[month] = "done"
        logger.info("Пересчёт KPI за %s выполнен", month)

@app.post("/kpi/recalculate/{month}")
def recalculate(month: str, background: BackgroundTasks):
    if not MONTH_PATTERN.fullmatch(month) or month.startswith("0000"):
        raise ValidationError("Месяц должен быть в формате YYYY-MM", field="month")
    _recalc_statuses[month] = "pending"
    background.add_task(_recalculate, month)
    return {"status": "accepted", "month": month}

@app.get("/kpi/recalculate/{month}/status")
def recalculate_status(month: str):
    if not MONTH_PATTERN.fullmatch(month) or month.startswith("0000"):
        raise ValidationError("Месяц должен быть в формате YYYY-MM", field="month")
    return {"month": month, "status": _recalc_statuses.get(month, "unknown")}
