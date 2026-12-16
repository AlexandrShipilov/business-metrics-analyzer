from typing import Annotated

from fastapi import BackgroundTasks, Depends, FastAPI, Path, Request
from fastapi.responses import JSONResponse

from src.domain.exceptions import ConflictError, NotFoundError, ValidationError
from src.schemas.sale import SaleCreate, SaleRead, SaleUpdate
from src.services.kpi_service import KpiService
from src.services.sale_service import SaleService
from src.uow import UnitOfWork

app = FastAPI()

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

def recalculate_kpi_in_background(month: str) -> None:
    service = KpiService(UnitOfWork())
    service.calculate_for_month(month)


@app.post("/kpi/recalculate/{month}", status_code=202)
def recalculate_kpi(
    month: Annotated[str, Path(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$")],
    background_tasks: BackgroundTasks,
) -> dict[str, str]:
    if month.startswith("0000"):
        raise ValidationError("Год должен быть больше нуля", field="month")

    background_tasks.add_task(recalculate_kpi_in_background, month)
    return {"status": "accepted"}
    background_tasks.add_task(recalculate_kpi_in_background, month)
    return {"status": "accepted"}