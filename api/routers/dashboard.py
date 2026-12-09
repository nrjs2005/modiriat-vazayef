"""روتر داشبورد؛ آمار همان داشبورد وب را برمی‌گرداند."""

from fastapi import APIRouter, Depends

from apps.accounts.models import User
from apps.tasks import services

from .. import serializers
from ..deps import get_current_user
from ..schemas.dashboard import DashboardOut

router = APIRouter(prefix='/api/dashboard', tags=['داشبورد'])


def _serialize_tasks(tasks):
    return [serializers.task_detail(task) for task in tasks]


@router.get('', response_model=DashboardOut, summary='آمار داشبورد')
def dashboard(current_user: User = Depends(get_current_user)):
    data = services.dashboard_data(current_user)

    return {
        'total': data['total'],
        'todo': data['todo'],
        'in_progress': data['in_progress'],
        'review': data['review'],
        'done': data['done'],
        'canceled': data['canceled'],
        'overdue': data['overdue'],
        'unassigned': data['unassigned'],
        'progress_percent': data['progress_percent'],
        'overdue_tasks': _serialize_tasks(data['overdue_tasks']),
        'upcoming_tasks': _serialize_tasks(data['upcoming_tasks']),
        'recent_tasks': _serialize_tasks(data['recent_tasks']),
        'departments': [
            {
                'name': row['department__name'],
                'total': row['total'],
                'done': row['done'],
            }
            for row in data.get('departments', [])
        ],
        'workload': [
            {
                'name': row['assignee__full_name'],
                'username': row['assignee__username'],
                'open_tasks': row['open_tasks'],
            }
            for row in data.get('workload', [])
        ],
    }
