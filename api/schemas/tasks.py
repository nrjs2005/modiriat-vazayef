"""اسکیماهای وظایف و یادداشت‌ها."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from .common import DepartmentBrief, UserBrief

StatusValue = Literal['todo', 'in_progress', 'review', 'done', 'canceled']
PriorityValue = Literal['low', 'medium', 'high', 'urgent']


class TaskOut(BaseModel):
    id: int
    title: str
    description: str
    priority: PriorityValue
    priority_display: str
    status: StatusValue
    status_display: str
    due_date: date | None = None
    department: DepartmentBrief | None = None
    created_by: UserBrief
    assignee: UserBrief | None = None
    created_at: datetime
    updated_at: datetime
    is_overdue: bool
    is_closed: bool
    comments_count: int


class TaskCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = ''
    priority: PriorityValue = 'medium'
    due_date: date | None = None
    department_id: int | None = None
    assignee_id: int | None = None


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = None
    priority: PriorityValue | None = None
    due_date: date | None = None
    department_id: int | None = None
    assignee_id: int | None = None


class AssignIn(BaseModel):
    assignee_id: int | None = Field(
        default=None,
        description='شناسه‌ی مسئول جدید؛ null یعنی بدون مسئول',
    )


class StatusIn(BaseModel):
    status: StatusValue


class CommentIn(BaseModel):
    body: str = Field(min_length=1, max_length=5000)


class CommentOut(BaseModel):
    id: int
    task_id: int
    author: UserBrief
    body: str
    created_at: datetime
