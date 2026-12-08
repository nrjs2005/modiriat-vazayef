"""قواعد کاری سامانه.

هر قاعده‌ای که «چه کسی چه کاری می‌تواند بکند» را اینجا می‌نویسیم،
نه داخل View. این‌طوری قواعد یک‌جا هستند و تست کردنشان ساده است.
"""

from datetime import timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, Q
from django.utils import timezone

from .models import Task


def visible_tasks(user):
    """وظایفی که این کاربر اجازه‌ی دیدنشان را دارد."""
    tasks = Task.objects.select_related('assignee', 'department', 'created_by')
    if user.can_view_all_tasks:
        return tasks
    return tasks.filter(assignee=user)


def can_view_task(user, task):
    return user.can_view_all_tasks or task.assignee_id == user.id


def dashboard_data(user):
    """آمار و داده‌های داشبورد، بر اساس دسترسی کاربر."""
    tasks = visible_tasks(user)
    today = timezone.localdate()
    week_later = today + timedelta(days=7)
    closed_statuses = [Task.Status.DONE, Task.Status.CANCELED]

    status_counts = {
        row['status']: row['total']
        for row in tasks.values('status').annotate(total=Count('id'))
    }
    total = sum(status_counts.values())
    done = status_counts.get(Task.Status.DONE, 0)

    overdue_qs = (
        tasks.filter(due_date__lt=today)
        .exclude(status__in=closed_statuses)
        .order_by('due_date')
    )
    upcoming_tasks = (
        tasks.filter(due_date__gte=today, due_date__lte=week_later)
        .exclude(status__in=closed_statuses)
        .order_by('due_date')[:5]
    )

    data = {
        'total': total,
        'status_counts': status_counts,
        'todo': status_counts.get(Task.Status.TODO, 0),
        'in_progress': status_counts.get(Task.Status.IN_PROGRESS, 0),
        'review': status_counts.get(Task.Status.REVIEW, 0),
        'done': done,
        'canceled': status_counts.get(Task.Status.CANCELED, 0),
        'overdue': overdue_qs.count(),
        'overdue_tasks': overdue_qs[:5],
        'upcoming_tasks': upcoming_tasks,
        'recent_tasks': tasks.order_by('-updated_at')[:6],
        'progress_percent': round(done * 100 / total) if total else 0,
        'unassigned': tasks.filter(assignee__isnull=True)
        .exclude(status__in=closed_statuses)
        .count(),
    }

    if user.can_view_all_tasks:
        data['departments'] = (
            tasks.values('department__name')
            .annotate(
                total=Count('id'),
                done=Count('id', filter=Q(status=Task.Status.DONE)),
            )
            .order_by('-total')[:10]
        )
        data['workload'] = (
            tasks.exclude(status__in=closed_statuses)
            .values('assignee__full_name', 'assignee__username')
            .annotate(open_tasks=Count('id'))
            .order_by('-open_tasks')[:6]
        )

    return data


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
