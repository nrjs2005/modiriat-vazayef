from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render

from . import services
from .models import Task


@login_required
def task_list(request):
    """لیست وظایف؛ کارمند فقط وظایف خودش را می‌بیند، مدیر همه را."""
    visible = services.visible_tasks(request.user)

    stats = {
        'total': visible.count(),
        'todo': visible.filter(status=Task.Status.TODO).count(),
        'in_progress': visible.filter(status=Task.Status.IN_PROGRESS).count(),
        'done': visible.filter(status=Task.Status.DONE).count(),
        'overdue': sum(1 for task in visible if task.is_overdue),
    }

    tasks = visible

    status = request.GET.get('status', '').strip()
    if status in Task.Status.values:
        tasks = tasks.filter(status=status)

    priority = request.GET.get('priority', '').strip()
    if priority in Task.Priority.values:
        tasks = tasks.filter(priority=priority)

    query = request.GET.get('q', '').strip()
    if query:
        tasks = tasks.filter(
            Q(title__icontains=query) | Q(description__icontains=query)
        )

    context = {
        'tasks': tasks,
        'stats': stats,
        'status_choices': Task.Status.choices,
        'priority_choices': Task.Priority.choices,
        'current_status': status,
        'current_priority': priority,
        'query': query,
    }
    return render(request, 'tasks/task_list.html', context)
