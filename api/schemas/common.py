"""اسکیماهای مشترک API."""

from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar('T')


class Message(BaseModel):
    """پاسخ کوتاه متنی (مثلاً نتیجه‌ی حذف)."""

    detail: str


class Page(BaseModel, Generic[T]):
    """ساختار استاندارد پاسخ‌های صفحه‌بندی‌شده."""

    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int


class DepartmentBrief(BaseModel):
    id: int
    name: str


class UserBrief(BaseModel):
    id: int
    username: str
    full_name: str
    role: str
    department: DepartmentBrief | None = None


class Choice(BaseModel):
    value: str
    label: str
