from decimal import Decimal
from pydantic import BaseModel, Field


class ProductCreate(BaseModel):
    product_name: str = Field(min_length=1, max_length=100)
    product_price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    category_id: int = Field(gt=0)
    description: str | None = None


class ProductUpdate(BaseModel):
    product_name: str | None = Field(default=None, min_length=1, max_length=100)
    product_price: Decimal | None = Field(
        default=None, ge=0, max_digits=10, decimal_places=2
    )
    category_id: int | None = Field(default=None, gt=0)
    description: str | None = None


class ProductRead(BaseModel):
    id: int
    product_name: str
    product_price: Decimal
    category_id: int
    description: str | None

    model_config = {"from_attributes": True}
