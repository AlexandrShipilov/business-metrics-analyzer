from sqlalchemy.orm import Session
from src.models.user import User
from src.repositories.base import AbstractRepository


class SqlUserRepository(AbstractRepository[User]):

    def __init__(self, session: Session):
        self.session = session

    def add(self, user: User) -> None:
        self.session.add(user)

    def get(self, user_id: int) -> User | None:
        return self.session.get(User, user_id)

    def delete(self, user_id: int) -> None:
        user = self.get(user_id)
        if user:
            self.session.delete(user)
