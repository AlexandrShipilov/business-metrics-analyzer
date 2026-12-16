from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class SaleCreate(BaseModel):
    sale_date: date
    sale_revenue: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    sale_cost: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    user_id: int = Field(gt=0)
    product_ids: list[int] = Field(min_length=1)


class SaleUpdate(BaseModel):
    sale_revenue: Decimal | None = Field(
        default=None, gt=0, max_digits=12, decimal_places=2
    )
    sale_cost: Decimal | None = Field(
        default=None, ge=0, max_digits=12, decimal_places=2
    )


class SaleRead(BaseModel):
    id: int
    sale_date: date
    sale_revenue: Decimal
    sale_cost: Decimal
    user_id: int

    model_config = {"from_attributes": True}
