"""توابع کمکی مشترک روترها."""

from fastapi import HTTPException, status

from apps.accounts.models import User
from apps.departments.models import Department
from apps.tasks.models import Task


def get_department_or_404(department_id):
    department = Department.objects.filter(pk=department_id).first()
    if department is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='واحد سازمانی پیدا نشد.',
        )
    return department


def get_active_user_or_400(user_id):
    user = User.objects.select_related('department').filter(pk=user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='کاربر پیدا نشد.',
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='کاربر انتخاب‌شده غیرفعال است.',
        )
    return user


def get_task_or_404(task_id):
    task = (
        Task.objects.select_related(
            'assignee__department',
            'created_by__department',
            'department',
        )
        .filter(pk=task_id)
        .first()
    )
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='وظیفه پیدا نشد.',
        )
    return task
