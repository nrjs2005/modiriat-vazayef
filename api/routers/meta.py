"""روتر اطلاعات کمکی: نقش‌ها، وضعیت‌ها و اولویت‌ها."""

from fastapi import APIRouter, Depends

from apps.accounts.models import User
from apps.tasks.models import Task

from ..deps import get_current_user
from ..schemas.meta import MetaOut

router = APIRouter(prefix='/api/meta', tags=['اطلاعات کمکی'])


@router.get('/choices', response_model=MetaOut, summary='گزینه‌های مجاز و دسترسی‌ها')
def choices(current_user: User = Depends(get_current_user)):
    is_admin = current_user.is_superuser or current_user.role == User.Role.ADMIN

    return {
        'roles': [
            {'value': value, 'label': label} for value, label in User.Role.choices
        ],
        'statuses': [
            {'value': value, 'label': label} for value, label in Task.Status.choices
        ],
        'priorities': [
            {'value': value, 'label': label} for value, label in Task.Priority.choices
        ],
        'permissions': {
            'can_manage_users': is_admin,
            'can_manage_departments': is_admin,
            'can_view_all_tasks': current_user.can_view_all_tasks,
            'can_manage_tasks': current_user.is_manager,
            'can_comment_all_tasks': current_user.is_manager,
        },
    }
