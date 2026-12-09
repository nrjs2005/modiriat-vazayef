"""اسکیماهای کاربران."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from .common import DepartmentBrief

RoleValue = Literal['admin', 'hr', 'manager', 'employee']


class UserOut(BaseModel):
    id: int
    username: str
    full_name: str
    email: str
    phone: str
    role: RoleValue
    role_display: str
    department: DepartmentBrief | None = None
    is_active: bool
    is_locked: bool
    date_joined: datetime
    last_login: datetime | None = None


class UserCreate(BaseModel):
    username: str = Field(
        min_length=3,
        max_length=150,
        pattern=r'^[\w.@+-]+$',
        description='نام کاربری؛ فقط حروف، عدد و نویسه‌های @ . + - _',
    )
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(default='', max_length=150)
    email: str = Field(default='', max_length=254)
    phone: str = Field(default='', max_length=20)
    role: RoleValue = 'employee'
    department_id: int | None = None
    is_active: bool = True


class UserUpdate(BaseModel):
    username: str | None = Field(
        default=None,
        min_length=3,
        max_length=150,
        pattern=r'^[\w.@+-]+$',
    )
    password: str | None = Field(default=None, min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=150)
    email: str | None = Field(default=None, max_length=254)
    phone: str | None = Field(default=None, max_length=20)
    role: RoleValue | None = None
    department_id: int | None = None
    is_active: bool | None = None
