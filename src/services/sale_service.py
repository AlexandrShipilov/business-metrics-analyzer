from src.domain.exceptions import NotFoundError, ValidationError
from src.models import Product, Sale
from src.schemas.sale import SaleCreate, SaleRead, SaleUpdate
from src.uow import UnitOfWork


class SaleService:

    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def create(self, data: SaleCreate) -> SaleRead:
        with self.uow:
            self._ensure_manager_exists(data.user_id)
            products = [
                self._ensure_product_exists(product_id)
                for product_id in data.product_ids
            ]
            sale = Sale(
                sale_date=data.sale_date,
                sale_revenue=data.sale_revenue,
                sale_cost=data.sale_cost,
                user_id=data.user_id,
                products=products,
            )
            self.uow.sales.add(sale)
            self.uow.commit()
            return SaleRead.model_validate(sale)

    def get(self, sale_id: int) -> SaleRead:
        with self.uow:
            sale = self.uow.sales.get(sale_id)
            if not sale:
                raise NotFoundError(f"Продажа {sale_id} не найдена")
            return SaleRead.model_validate(sale)

    def list_by_month(self, month: str) -> list[SaleRead]:
        with self.uow:
            return [
                SaleRead.model_validate(sale)
                for sale in self.uow.sales.list_by_month(month)
            ]

    def update(self, sale_id: int, data: SaleUpdate) -> SaleRead:
        with self.uow:
            sale = self.uow.sales.get(sale_id)
            if not sale:
                raise NotFoundError(f"Продажа {sale_id} не найдена")
            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(sale, field, value)
            self.uow.commit()
            return SaleRead.model_validate(sale)

    def delete(self, sale_id: int) -> None:
        with self.uow:
            if not self.uow.sales.get(sale_id):
                raise NotFoundError(f"Продажа {sale_id} не найдена")
            self.uow.sales.delete(sale_id)
            self.uow.commit()

    def _ensure_product_exists(self, product_id: int) -> Product:
        product = self.uow.products.get(product_id)
        if not product:
            raise ValidationError(
                f"Товар {product_id} не существует", field="product_ids"
            )
        return product

    def _ensure_manager_exists(self, user_id: int) -> None:
        if not self.uow.users.get(user_id):
            raise ValidationError(
                f"Менеджер {user_id} не существует", field="user_id"
            )
