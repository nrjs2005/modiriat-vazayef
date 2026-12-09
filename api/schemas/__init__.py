"""اسکیماهای API؛ همه از اینجا قابل import هستند."""

from .auth import LoginResponse, PasswordChangeIn
from .common import Choice, DepartmentBrief, Message, Page, UserBrief
from .dashboard import DashboardOut, DepartmentStat, WorkloadStat
from .departments import DepartmentCreate, DepartmentOut, DepartmentUpdate
from .meta import MetaOut, PermissionsOut
from .tasks import (
    AssignIn,
    CommentIn,
    CommentOut,
    PriorityValue,
    StatusIn,
    StatusValue,
    TaskCreate,
    TaskOut,
    TaskUpdate,
)
from .users import RoleValue, UserCreate, UserOut, UserUpdate

__all__ = [
    'AssignIn',
    'Choice',
    'CommentIn',
    'CommentOut',
    'DashboardOut',
    'DepartmentBrief',
    'DepartmentCreate',
    'DepartmentOut',
    'DepartmentStat',
    'DepartmentUpdate',
    'LoginResponse',
    'Message',
    'MetaOut',
    'Page',
    'PasswordChangeIn',
    'PermissionsOut',
    'PriorityValue',
    'RoleValue',
    'StatusIn',
    'StatusValue',
    'TaskCreate',
    'TaskOut',
    'TaskUpdate',
    'UserBrief',
    'UserCreate',
    'UserOut',
    'UserUpdate',
    'WorkloadStat',
]
