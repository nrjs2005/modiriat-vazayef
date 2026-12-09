"""روتر کاربران با رعایت ماتریس دسترسی چهار نقش."""

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from fastapi import APIRouter, Depends, HTTPException, Query, status

from apps.accounts.models import User

from .. import serializers
from ..deps import get_current_user, require_roles
from ..helpers import get_department_or_404
from ..pagination import paginate
from ..schemas.common import Message, Page
from ..schemas.users import UserCreate, UserOut, UserUpdate

router = APIRouter(prefix='/api/users', tags=['کاربران'])

_ADMIN_ONLY = require_roles(User.Role.ADMIN)
_MANAGER_ROLES = (User.Role.ADMIN, User.Role.HR)


def _get_user_or_404(user_id):
    user = User.objects.select_related('department').filter(pk=user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='کاربر پیدا نشد.',
        )
    return user


def _can_read(current_user, target):
    if current_user.is_superuser or current_user.role in _MANAGER_ROLES:
        return True
    if current_user.role == User.Role.MANAGER:
        return (
            current_user.department_id is not None
            and target.department_id == current_user.department_id
        )
    return current_user.pk == target.pk


def _validate_password(password, user=None):
    try:
        validate_password(password, user)
    except DjangoValidationError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='؛ '.join(error.messages),
        )


def _ensure_not_last_admin(target, *, new_role=None, new_active=None):
    """جلوگیری از حذف دسترسی آخرین مدیر فعال سامانه."""
    role_after = new_role if new_role is not None else target.role
    active_after = new_active if new_active is not None else target.is_active
    still_admin = role_after == User.Role.ADMIN and active_after

    if target.role == User.Role.ADMIN and target.is_active and not still_admin:
        others = (
            User.objects.filter(role=User.Role.ADMIN, is_active=True)
            .exclude(pk=target.pk)
            .count()
        )
        if others == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='این کاربر آخرین مدیر فعال سامانه است و دسترسی او قابل حذف نیست.',
            )


@router.get('', response_model=Page[UserOut], summary='فهرست کاربران')
def list_users(
    current_user: User = Depends(get_current_user),
    q: str | None = Query(default=None, description='جستجو در نام کاربری، نام و ایمیل'),
    role: str | None = Query(default=None, description='admin | hr | manager | employee'),
    department_id: int | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
):
    queryset = User.objects.select_related('department').order_by(
        'full_name', 'username',
    )

    if current_user.is_superuser or current_user.role in _MANAGER_ROLES:
        pass
    elif current_user.role == User.Role.MANAGER:
        if current_user.department_id is None:
            queryset = queryset.none()
        else:
            queryset = queryset.filter(department_id=current_user.department_id)
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='شما اجازه‌ی مشاهده‌ی فهرست کاربران را ندارید.',
        )

    if q:
        queryset = queryset.filter(
            Q(username__icontains=q)
            | Q(full_name__icontains=q)
            | Q(email__icontains=q)
        )
    if role:
        if role not in User.Role.values:
            raise HTTPException(400, 'نقش انتخاب‌شده معتبر نیست.')
        queryset = queryset.filter(role=role)
    if department_id is not None:
        queryset = queryset.filter(department_id=department_id)
    if is_active is not None:
        queryset = queryset.filter(is_active=is_active)

    data = paginate(queryset, page=page, page_size=page_size)
    data['items'] = [serializers.user_detail(user) for user in data['items']]
    return data


@router.get('/{user_id}', response_model=UserOut, summary='جزئیات یک کاربر')
def get_user(user_id: int, current_user: User = Depends(get_current_user)):
    target = _get_user_or_404(user_id)
    if not _can_read(current_user, target):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='شما اجازه‌ی مشاهده‌ی این کاربر را ندارید.',
        )
    return serializers.user_detail(target)


@router.post(
    '',
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary='ساخت کاربر (فقط مدیر سامانه)',
)
def create_user(payload: UserCreate, current_user: User = Depends(_ADMIN_ONLY)):
    if User.objects.filter(username__iexact=payload.username).exists():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail='این نام کاربری قبلاً ثبت شده است.',
        )

    _validate_password(payload.password)
    department = (
        get_department_or_404(payload.department_id)
        if payload.department_id is not None
        else None
    )

    user = User.objects.create_user(
        username=payload.username,
        password=payload.password,
        full_name=payload.full_name,
        email=payload.email,
        phone=payload.phone,
        role=payload.role,
        department=department,
        is_active=payload.is_active,
    )
    return serializers.user_detail(user)


@router.patch(
    '/{user_id}',
    response_model=UserOut,
    summary='ویرایش کاربر (فقط مدیر سامانه)',
)
def update_user(
    user_id: int,
    payload: UserUpdate,
    current_user: User = Depends(_ADMIN_ONLY),
):
    target = _get_user_or_404(user_id)
    data = payload.model_dump(exclude_unset=True)

    if data.get('username') is not None:
        username = data['username'].strip()
        if not username:
            raise HTTPException(400, 'نام کاربری نمی‌تواند خالی باشد.')
        if (
            User.objects.filter(username__iexact=username)
            .exclude(pk=target.pk)
            .exists()
        ):
            raise HTTPException(409, 'این نام کاربری قبلاً ثبت شده است.')
        target.username = username

    if data.get('password'):
        _validate_password(data['password'], target)
        target.set_password(data['password'])

    for field in ('full_name', 'email', 'phone'):
        if data.get(field) is not None:
            setattr(target, field, data[field])

    new_role = data.get('role')
    new_active = data.get('is_active')

    if new_role is not None or new_active is not None:
        _ensure_not_last_admin(target, new_role=new_role, new_active=new_active)

    if new_role is not None:
        target.role = new_role

    if new_active is not None:
        if target.pk == current_user.pk and not new_active:
            raise HTTPException(400, 'نمی‌توانید حساب خودتان را غیرفعال کنید.')
        target.is_active = new_active

    if 'department_id' in data:
        target.department = (
            get_department_or_404(data['department_id'])
            if data['department_id'] is not None
            else None
        )

    target.save()
    return serializers.user_detail(target)


@router.delete(
    '/{user_id}',
    response_model=Message,
    summary='غیرفعال‌سازی کاربر (فقط مدیر سامانه)',
    description='حذف نرم: کاربر غیرفعال می‌شود و سوابق وظایف/یادداشت‌ها حفظ می‌شوند.',
)
def delete_user(user_id: int, current_user: User = Depends(_ADMIN_ONLY)):
    target = _get_user_or_404(user_id)

    if target.pk == current_user.pk:
        raise HTTPException(400, 'نمی‌توانید حساب خودتان را غیرفعال کنید.')

    if not target.is_active:
        return {'detail': 'این کاربر از قبل غیرفعال است.'}

    _ensure_not_last_admin(target, new_active=False)

    target.is_active = False
    target.save(update_fields=['is_active'])
    return {'detail': 'کاربر غیرفعال شد و سوابق او حفظ می‌شود.'}
