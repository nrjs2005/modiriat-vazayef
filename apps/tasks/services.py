"""قواعد کاری سامانه.

هر قاعده‌ای که «چه کسی چه کاری می‌تواند بکند» را اینجا می‌نویسیم،
نه داخل View. این‌طوری قواعد یک‌جا هستند و تست کردنشان ساده است.
"""

from django.core.exceptions import PermissionDenied, ValidationError

from .models import Task


def visible_tasks(user):
    """وظایفی که این کاربر اجازه‌ی دیدنشان را دارد."""
    tasks = Task.objects.select_related('assignee', 'department', 'created_by')
    if user.can_view_all_tasks:
        return tasks
    return tasks.filter(assignee=user)


def can_view_task(user, task):
    return user.can_view_all_tasks or task.assignee_id == user.id


def assign_task(*, task, assignee, by_user):
    """تخصیص وظیفه به یک کارمند."""
    if not by_user.is_manager:
        raise PermissionDenied('فقط مدیر واحد یا مدیر سامانه می‌تواند وظیفه تخصیص دهد.')
    if task.is_closed:
        raise ValidationError('وظیفه‌ی بسته‌شده قابل تخصیص مجدد نیست.')
    if assignee is not None and not assignee.is_active:
        raise ValidationError('کاربر انتخاب‌شده غیرفعال است.')

    task.assignee = assignee
    task.save(update_fields=['assignee', 'updated_at'])
    return task


def change_task_status(*, task, new_status, by_user):
    """تغییر وضعیت وظیفه توسط مسئول انجام یا مدیر."""
    if new_status not in Task.Status.values:
        raise ValidationError('وضعیت انتخاب‌شده معتبر نیست.')
    if not (by_user.is_manager or task.assignee_id == by_user.id):
        raise PermissionDenied('فقط مسئول انجام وظیفه یا مدیر می‌تواند وضعیت را تغییر دهد.')
    if task.is_closed:
        raise ValidationError('وظیفه بسته شده است و وضعیت آن تغییر نمی‌کند.')

    task.status = new_status
    task.save(update_fields=['status', 'updated_at'])
    return task
