"""اسکیماهای داشبورد."""

from pydantic import BaseModel

from .tasks import TaskOut


class DepartmentStat(BaseModel):
    name: str | None = None
    total: int
    done: int


class WorkloadStat(BaseModel):
    name: str | None = None
    username: str | None = None
    open_tasks: int


class DashboardOut(BaseModel):
    total: int
    todo: int
    in_progress: int
    review: int
    done: int
    canceled: int
    overdue: int
    unassigned: int
    progress_percent: int
    overdue_tasks: list[TaskOut]
    upcoming_tasks: list[TaskOut]
    recent_tasks: list[TaskOut]
    departments: list[DepartmentStat] = []
    workload: list[WorkloadStat] = []
