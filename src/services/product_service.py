from src.domain.exceptions import NotFoundError
from src.models import Product
from src.schemas.product import ProductCreate, ProductRead, ProductUpdate
from src.uow import UnitOfWork


class ProductService:

    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def create(self, data: ProductCreate) -> ProductRead:
        with self.uow:
            product = Product(**data.model_dump())
            self.uow.products.add(product)
            self.uow.commit()
            return ProductRead.model_validate(product)

    def get(self, product_id: int) -> ProductRead:
        with self.uow:
            product = self.uow.products.get(product_id)
            if not product:
                raise NotFoundError(f"Товар {product_id} не найден")
            return ProductRead.model_validate(product)

    def update(self, product_id: int, data: ProductUpdate) -> ProductRead:
        with self.uow:
            product = self.uow.products.get(product_id)
            if not product:
                raise NotFoundError(f"Товар {product_id} не найден")
            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(product, field, value)
            self.uow.commit()
            return ProductRead.model_validate(product)

    def delete(self, product_id: int) -> None:
        with self.uow:
            if not self.uow.products.get(product_id):
                raise NotFoundError(f"Товар {product_id} не найден")
            self.uow.products.delete(product_id)
            self.uow.commit()
