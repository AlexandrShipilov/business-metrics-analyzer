from src.domain.exceptions import ConflictError, NotFoundError
from src.models import User
from src.schemas.manager import ManagerCreate, ManagerRead, ManagerUpdate
from src.uow import UnitOfWork


class ManagerService:

    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def create(self, data: ManagerCreate) -> ManagerRead:
        with self.uow:
            manager = User(**data.model_dump())
            self.uow.users.add(manager)
            self.uow.commit()
            return ManagerRead.model_validate(manager)

    def get(self, manager_id: int) -> ManagerRead:
        with self.uow:
            manager = self.uow.users.get(manager_id)
            if not manager:
                raise NotFoundError(f"Менеджер {manager_id} не найден")
            return ManagerRead.model_validate(manager)

    def update(self, manager_id: int, data: ManagerUpdate) -> ManagerRead:
        with self.uow:
            manager = self.uow.users.get(manager_id)
            if not manager:
                raise NotFoundError(f"Менеджер {manager_id} не найден")
            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(manager, field, value)
            self.uow.commit()
            return ManagerRead.model_validate(manager)

    def delete(self, manager_id: int) -> None:
        with self.uow:
            manager = self.uow.users.get(manager_id)
            if not manager:
                raise NotFoundError(f"Менеджер {manager_id} не найден")
            if self.uow.sales.list_by_user(manager_id):
                raise ConflictError("Нельзя удалить менеджера с активными заказами")
            self.uow.users.delete(manager_id)
            self.uow.commit()
