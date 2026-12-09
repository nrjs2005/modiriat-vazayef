"""روتر واحدهای سازمانی."""

from django.db.models import Count, Q
from fastapi import APIRouter, Depends, HTTPException, Query, status

from apps.accounts.models import User
from apps.departments.models import Department

from .. import serializers
from ..deps import get_current_user, require_roles
from ..helpers import get_active_user_or_400
from ..pagination import paginate
from ..schemas.common import Message, Page
from ..schemas.departments import DepartmentCreate, DepartmentOut, DepartmentUpdate

router = APIRouter(prefix='/api/departments', tags=['واحدهای سازمانی'])

_ADMIN_ONLY = require_roles(User.Role.ADMIN)


def _get_department_or_404(department_id):
    department = (
        Department.objects.select_related('manager__department')
        .filter(pk=department_id)
        .first()
    )
    if department is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='واحد سازمانی پیدا نشد.',
        )
    return department


def _get_manager_or_400(manager_id):
    if manager_id is None:
        return None
    manager = get_active_user_or_400(manager_id)
    return manager


def _base_queryset():
    return Department.objects.select_related('manager__department').annotate(
        members_count=Count('members', distinct=True),
        tasks_count=Count('tasks', distinct=True),
    )


@router.get('', response_model=Page[DepartmentOut], summary='فهرست واحدها')
def list_departments(
    current_user: User = Depends(get_current_user),
    q: str | None = Query(default=None, description='جستجو در نام واحد'),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    queryset = _base_queryset().order_by('name')
    if q:
        queryset = queryset.filter(Q(name__icontains=q) | Q(description__icontains=q))

    data = paginate(queryset, page=page, page_size=page_size)
    data['items'] = [
        serializers.department_detail(
            department,
            members_count=department.members_count,
            tasks_count=department.tasks_count,
        )
        for department in data['items']
    ]
    return data


@router.get('/{department_id}', response_model=DepartmentOut, summary='جزئیات واحد')
def get_department(
    department_id: int,
    current_user: User = Depends(get_current_user),
):
    department = _get_department_or_404(department_id)
    return serializers.department_detail(department)


@router.post(
    '',
    response_model=DepartmentOut,
    status_code=status.HTTP_201_CREATED,
    summary='ساخت واحد (فقط مدیر سامانه)',
)
def create_department(
    payload: DepartmentCreate,
    current_user: User = Depends(_ADMIN_ONLY),
):
    name = payload.name.strip()
    if Department.objects.filter(name__iexact=name).exists():
        raise HTTPException(409, 'واحدی با این نام قبلاً ساخته شده است.')

    department = Department.objects.create(
        name=name,
        description=payload.description,
        manager=_get_manager_or_400(payload.manager_id),
    )
    return serializers.department_detail(department)


@router.patch(
    '/{department_id}',
    response_model=DepartmentOut,
    summary='ویرایش واحد (فقط مدیر سامانه)',
)
def update_department(
    department_id: int,
    payload: DepartmentUpdate,
    current_user: User = Depends(_ADMIN_ONLY),
):
    department = _get_department_or_404(department_id)
    data = payload.model_dump(exclude_unset=True)

    if data.get('name') is not None:
        name = data['name'].strip()
        if not name:
            raise HTTPException(400, 'نام واحد نمی‌تواند خالی باشد.')
        if (
            Department.objects.filter(name__iexact=name)
            .exclude(pk=department.pk)
            .exists()
        ):
            raise HTTPException(409, 'واحدی با این نام قبلاً ساخته شده است.')
        department.name = name

    if data.get('description') is not None:
        department.description = data['description']

    if 'manager_id' in data:
        department.manager = _get_manager_or_400(data['manager_id'])

    department.save()
    return serializers.department_detail(department)


@router.delete(
    '/{department_id}',
    response_model=Message,
    summary='حذف واحد (فقط مدیر سامانه)',
    description='اگر واحد کاربر یا وظیفه داشته باشد، حذف انجام نمی‌شود (خطای ۴۰۹).',
)
def delete_department(
    department_id: int,
    current_user: User = Depends(_ADMIN_ONLY),
):
    department = _get_department_or_404(department_id)

    if department.members.exists() or department.tasks.exists():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail='این واحد کاربر یا وظیفه دارد؛ ابتدا آن‌ها را جابه‌جا یا حذف کنید.',
        )

    title = department.name
    department.delete()
    return {'detail': f'واحد «{title}» حذف شد.'}
