"""روتر وظایف: CRUD، تخصیص، وضعیت و یادداشت‌ها."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, Q
from django.utils import timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status

from apps.accounts.models import User
from apps.tasks import services
from apps.tasks.models import Comment, Task

from .. import serializers
from ..deps import get_current_user, require_roles
from ..helpers import (
    get_active_user_or_400,
    get_department_or_404,
    get_task_or_404,
)
from ..pagination import paginate
from ..schemas.common import Message, Page
from ..schemas.tasks import (
    AssignIn,
    CommentIn,
    CommentOut,
    StatusIn,
    TaskCreate,
    TaskOut,
    TaskUpdate,
)

router = APIRouter(prefix='/api/tasks', tags=['وظایف'])

_MANAGERS = require_roles(User.Role.ADMIN, User.Role.MANAGER)
_CLOSED_STATUSES = [Task.Status.DONE, Task.Status.CANCELED]


def _get_visible_task(current_user, task_id):
    task = get_task_or_404(task_id)
    if not services.can_view_task(current_user, task):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='شما به این وظیفه دسترسی ندارید.',
        )
    return task


def _raise_service_error(error):
    """خطاهای سرویس جنگو را به پاسخ HTTP مناسب تبدیل می‌کند."""
    if isinstance(error, PermissionDenied):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(error))
    messages = getattr(error, 'messages', None) or [str(error)]
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail='؛ '.join(messages),
    )


@router.get('', response_model=Page[TaskOut], summary='فهرست وظایف')
def list_tasks(
    current_user: User = Depends(get_current_user),
    status: str | None = Query(default=None, description='وضعیت وظیفه'),
    priority: str | None = Query(default=None, description='اولویت وظیفه'),
    department_id: int | None = Query(default=None),
    assignee_id: int | None = Query(default=None),
    overdue: bool | None = Query(default=None, description='فقط وظایف گذشته از مهلت'),
    q: str | None = Query(default=None, description='جستجو در عنوان و توضیحات'),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
):
    queryset = services.visible_tasks(current_user).order_by('-created_at')

    if status:
        if status not in Task.Status.values:
            raise HTTPException(400, 'وضعیت انتخاب‌شده معتبر نیست.')
        queryset = queryset.filter(status=status)
    if priority:
        if priority not in Task.Priority.values:
            raise HTTPException(400, 'اولویت انتخاب‌شده معتبر نیست.')
        queryset = queryset.filter(priority=priority)
    if department_id is not None:
        queryset = queryset.filter(department_id=department_id)
    if assignee_id is not None:
        queryset = queryset.filter(assignee_id=assignee_id)
    if overdue:
        queryset = (
            queryset.filter(due_date__lt=timezone.localdate())
            .exclude(status__in=_CLOSED_STATUSES)
        )
    if q:
        queryset = queryset.filter(
            Q(title__icontains=q) | Q(description__icontains=q),
        )

    queryset = queryset.annotate(comments_count=Count('comments', distinct=True))

    data = paginate(queryset, page=page, page_size=page_size)
    data['items'] = [
        serializers.task_detail(task, comments_count=task.comments_count)
        for task in data['items']
    ]
    return data


@router.get('/{task_id}', response_model=TaskOut, summary='جزئیات یک وظیفه')
def get_task(task_id: int, current_user: User = Depends(get_current_user)):
    task = _get_visible_task(current_user, task_id)
    return serializers.task_detail(task)


@router.post(
    '',
    response_model=TaskOut,
    status_code=status.HTTP_201_CREATED,
    summary='ساخت وظیفه (مدیر سامانه/مدیر واحد)',
)
def create_task(payload: TaskCreate, current_user: User = Depends(_MANAGERS)):
    title = payload.title.strip()
    if len(title) < 3:
        raise HTTPException(400, 'عنوان وظیفه باید حداقل ۳ نویسه باشد.')

    if payload.due_date and payload.due_date < timezone.localdate():
        raise HTTPException(400, 'مهلت انجام نمی‌تواند در گذشته باشد.')

    assignee = (
        get_active_user_or_400(payload.assignee_id)
        if payload.assignee_id is not None
        else None
    )
    if payload.department_id is not None:
        department = get_department_or_404(payload.department_id)
    else:
        department = assignee.department if assignee else None

    task = Task.objects.create(
        title=title,
        description=payload.description,
        priority=payload.priority,
        due_date=payload.due_date,
        department=department,
        created_by=current_user,
        assignee=assignee,
    )
    return serializers.task_detail(task, comments_count=0)


@router.patch(
    '/{task_id}',
    response_model=TaskOut,
    summary='ویرایش وظیفه (مدیر سامانه/مدیر واحد)',
)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    current_user: User = Depends(_MANAGERS),
):
    task = _get_visible_task(current_user, task_id)
    data = payload.model_dump(exclude_unset=True)

    if data.get('title') is not None:
        title = data['title'].strip()
        if not title:
            raise HTTPException(400, 'عنوان وظیفه نمی‌تواند خالی باشد.')
        task.title = title
    if data.get('description') is not None:
        task.description = data['description']
    if data.get('priority') is not None:
        task.priority = data['priority']
    if 'due_date' in data:
        task.due_date = data['due_date']
    if 'department_id' in data:
        task.department = (
            get_department_or_404(data['department_id'])
            if data['department_id'] is not None
            else None
        )

    if 'assignee_id' in data:
        new_assignee = (
            get_active_user_or_400(data['assignee_id'])
            if data['assignee_id'] is not None
            else None
        )
        new_assignee_id = new_assignee.pk if new_assignee else None
        if new_assignee_id != task.assignee_id:
            try:
                services.assign_task(
                    task=task,
                    assignee=new_assignee,
                    by_user=current_user,
                )
            except (PermissionDenied, ValidationError) as error:
                _raise_service_error(error)

    task.save()
    task.refresh_from_db()
    return serializers.task_detail(task)


@router.delete(
    '/{task_id}',
    response_model=Message,
    summary='حذف وظیفه (مدیر سامانه/مدیر واحد)',
)
def delete_task(task_id: int, current_user: User = Depends(_MANAGERS)):
    task = _get_visible_task(current_user, task_id)
    title = task.title
    task.delete()
    return {'detail': f'وظیفه «{title}» حذف شد.'}


@router.post(
    '/{task_id}/assign',
    response_model=TaskOut,
    summary='تخصیص وظیفه به کارمند',
)
def assign_task(
    task_id: int,
    payload: AssignIn,
    current_user: User = Depends(_MANAGERS),
):
    task = _get_visible_task(current_user, task_id)
    assignee = (
        get_active_user_or_400(payload.assignee_id)
        if payload.assignee_id is not None
        else None
    )

    try:
        services.assign_task(task=task, assignee=assignee, by_user=current_user)
    except (PermissionDenied, ValidationError) as error:
        _raise_service_error(error)

    task.refresh_from_db()
    return serializers.task_detail(task)


@router.post(
    '/{task_id}/status',
    response_model=TaskOut,
    summary='تغییر وضعیت وظیفه',
    description='مدیر همه‌ی وظایف و کارمند فقط وظیفه‌ی خودش را می‌تواند تغییر دهد.',
)
def change_status(
    task_id: int,
    payload: StatusIn,
    current_user: User = Depends(get_current_user),
):
    task = _get_visible_task(current_user, task_id)

    try:
        services.change_task_status(
            task=task,
            new_status=payload.status,
            by_user=current_user,
        )
    except (PermissionDenied, ValidationError) as error:
        _raise_service_error(error)

    task.refresh_from_db()
    return serializers.task_detail(task)


@router.get(
    '/{task_id}/comments',
    response_model=list[CommentOut],
    summary='یادداشت‌های یک وظیفه',
)
def list_comments(task_id: int, current_user: User = Depends(get_current_user)):
    task = _get_visible_task(current_user, task_id)
    comments = task.comments.select_related('author__department').order_by('created_at')
    return [serializers.comment_detail(comment) for comment in comments]


@router.post(
    '/{task_id}/comments',
    response_model=CommentOut,
    status_code=status.HTTP_201_CREATED,
    summary='ثبت یادداشت روی وظیفه',
    description='مدیر یا مسئول انجام وظیفه می‌تواند یادداشت ثبت کند.',
)
def add_comment(
    task_id: int,
    payload: CommentIn,
    current_user: User = Depends(get_current_user),
):
    task = _get_visible_task(current_user, task_id)

    if not (current_user.is_manager or task.assignee_id == current_user.pk):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='شما اجازه‌ی ثبت یادداشت روی این وظیفه را ندارید.',
        )

    body = payload.body.strip()
    if not body:
        raise HTTPException(400, 'متن یادداشت نمی‌تواند خالی باشد.')

    comment = Comment.objects.create(
        task=task,
        author=current_user,
        body=body,
    )
    return serializers.comment_detail(comment)
