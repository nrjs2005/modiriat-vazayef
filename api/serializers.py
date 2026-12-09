"""تبدیل مدل‌های جنگو به دیکشنری‌های قابل استفاده در پاسخ API."""

from django.utils import timezone


def department_brief(department):
    if department is None:
        return None
    return {'id': department.pk, 'name': department.name}


def user_brief(user):
    if user is None:
        return None
    return {
        'id': user.pk,
        'username': user.username,
        'full_name': user.full_name or user.username,
        'role': user.role,
        'department': department_brief(user.department) if user.department_id else None,
    }


def user_detail(user):
    return {
        'id': user.pk,
        'username': user.username,
        'full_name': user.full_name or user.username,
        'email': user.email,
        'phone': user.phone,
        'role': user.role,
        'role_display': user.get_role_display(),
        'department': department_brief(user.department) if user.department_id else None,
        'is_active': user.is_active,
        'is_locked': bool(user.locked_until and user.locked_until > timezone.now()),
        'date_joined': user.date_joined,
        'last_login': user.last_login,
    }


def department_detail(department, *, members_count=None, tasks_count=None):
    return {
        'id': department.pk,
        'name': department.name,
        'description': department.description,
        'manager': user_brief(department.manager) if department.manager_id else None,
        'created_at': department.created_at,
        'members_count': (
            department.members.count() if members_count is None else members_count
        ),
        'tasks_count': (
            department.tasks.count() if tasks_count is None else tasks_count
        ),
    }


def task_detail(task, *, comments_count=None):
    return {
        'id': task.pk,
        'title': task.title,
        'description': task.description,
        'priority': task.priority,
        'priority_display': task.get_priority_display(),
        'status': task.status,
        'status_display': task.get_status_display(),
        'due_date': task.due_date,
        'department': department_brief(task.department) if task.department_id else None,
        'created_by': user_brief(task.created_by),
        'assignee': user_brief(task.assignee) if task.assignee_id else None,
        'created_at': task.created_at,
        'updated_at': task.updated_at,
        'is_overdue': task.is_overdue,
        'is_closed': task.is_closed,
        'comments_count': (
            task.comments.count() if comments_count is None else comments_count
        ),
    }


def comment_detail(comment):
    return {
        'id': comment.pk,
        'task_id': comment.task_id,
        'author': user_brief(comment.author),
        'body': comment.body,
        'created_at': comment.created_at,
    }
