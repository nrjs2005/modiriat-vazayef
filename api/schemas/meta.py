"""اسکیماهای اطلاعات کمکی (نقش‌ها، وضعیت‌ها، اولویت‌ها)."""

from pydantic import BaseModel

from .common import Choice


class PermissionsOut(BaseModel):
    can_manage_users: bool
    can_manage_departments: bool
    can_view_all_tasks: bool
    can_manage_tasks: bool
    can_comment_all_tasks: bool


class MetaOut(BaseModel):
    roles: list[Choice]
    statuses: list[Choice]
    priorities: list[Choice]
    permissions: PermissionsOut
