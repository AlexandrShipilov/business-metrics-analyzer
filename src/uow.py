from src.database import SessionLocal
from src.repositories.sale import SqlSaleRepository
from src.repositories.product import SqlProductRepository
from src.repositories.kpi import SqlKpiRepository
from src.repositories.user import SqlUserRepository

class UnitOfWork:

    def __init__(self, session_factory=SessionLocal):
        self.session_factory = session_factory

    def __enter__(self):
        self.session = self.session_factory()
        self.sales = SqlSaleRepository(self.session)
        self.products = SqlProductRepository(self.session)
        self.kpi = SqlKpiRepository(self.session)
        self.users = SqlUserRepository(self.session)
        return self
    
    def __exit__(self, exc_type, exc, tb):
        if exc_type is None:
            self.session.commit()
        else:
            self.session.rollback()
        self.session.close()

    def commit(self) -> None:
        self.session.commit()

    def rollback(self) -> None:
        self.session.rollback()
