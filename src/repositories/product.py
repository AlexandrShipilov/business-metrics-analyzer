from decimal import Decimal
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from sqlalchemy.engine import Row
from src.models.product import Product, Category
from src.repositories.base import AbstractRepository


class SqlProductRepository(AbstractRepository[Product]):

    def __init__(self, session: Session):
        self.session = session

    def add(self, product: Product) -> None:
        self.session.add(product)

    def get(self, product_id: int) -> Product | None:
        return self.session.get(Product, product_id)
    
    def delete(self, product_id: int) -> None:
        product = self.get(product_id)
        if product:
            self.session.delete(product)

    def list_by_category(self, category: str) -> list[Row[tuple[str, Decimal, str | None, str]]]:
        stmt = select(Product.product_name,
                      Product.product_price,
                      Product.description,
                      Category.category_name).join(Category, Product.category_id == Category.id)\
            .where(Category.category_name == category)\
            .order_by(Product.product_name)
        return list(self.session.execute(stmt).all())
    
    def average_price_by_category(self) -> list[Row[tuple[str, float]]]:
        stmt = select(Category.category_name,
                      func.avg(Product.product_price).label("avg_price"))\
                .outerjoin(Product, Product.category_id == Category.id)\
                .group_by(Category.id, Category.category_name)
        return list(self.session.execute(stmt).all())
    
    def total_products_by_category(self) -> list[Row[tuple[str, int]]]:
        stmt = select(Category.category_name,
                      func.count(Product.id).label("products_counts"))\
                .outerjoin(Product, Product.category_id == Category.id)\
                .group_by(Category.id)
        return list(self.session.execute(stmt).all())

    def total_products(self) -> int:
        stmt = select(func.count(Product.id).label("products_counts"))
        return self.session.execute(stmt).scalar() or 0