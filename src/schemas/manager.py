from datetime import datetime
from pydantic import BaseModel, Field


class ManagerCreate(BaseModel):
    user_name: str = Field(min_length=1, max_length=50)
    user_email: str = Field(min_length=3, max_length=100)
    password_hash: str = Field(min_length=1, max_length=255)
    role_id: int = Field(gt=0)


class ManagerUpdate(BaseModel):
    user_name: str | None = Field(default=None, min_length=1, max_length=50)
    user_email: str | None = Field(default=None, min_length=3, max_length=100)
    password_hash: str | None = Field(default=None, min_length=1, max_length=255)
    role_id: int | None = Field(default=None, gt=0)


class ManagerRead(BaseModel):
    id: int
    user_name: str
    user_email: str
    role_id: int
    created_date: datetime

    model_config = {"from_attributes": True}
