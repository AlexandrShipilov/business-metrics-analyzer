# Вариант А

from abc import ABC, abstractmethod
from typing import Generic, TypeVar
T = TypeVar("T")
class AbstractRepository(ABC, Generic[T]):

    @abstractmethod
    def add(self, entity: T) -> None: ...

    @abstractmethod
    def get(self, entity_id: int) -> T | None: ...
    
    @abstractmethod
    def delete(self, entity_id: int) -> None: ...