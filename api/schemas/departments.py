"""اسکیماهای واحدهای سازمانی."""

from datetime import datetime

from pydantic import BaseModel, Field

from .common import UserBrief


class DepartmentOut(BaseModel):
    id: int
    name: str
    description: str
    manager: UserBrief | None = None
    created_at: datetime
    members_count: int
    tasks_count: int


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str = ''
    manager_id: int | None = None


class DepartmentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    description: str | None = None
    manager_id: int | None = None
