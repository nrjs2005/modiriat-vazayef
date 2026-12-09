"""روتر احراز هویت: ورود، پروفایل و تغییر رمز."""

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from apps.accounts import services
from apps.accounts.models import User

from .. import serializers
from ..deps import get_current_user
from ..schemas.auth import LoginResponse, PasswordChangeIn
from ..schemas.common import Message
from ..schemas.users import UserOut
from ..security import create_access_token

router = APIRouter(prefix='/api/auth', tags=['احراز هویت'])

_AUTH_HEADER = {'WWW-Authenticate': 'Bearer'}


def _invalid_credentials():
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail='نام کاربری یا رمز عبور اشتباه است.',
        headers=_AUTH_HEADER,
    )


def _locked_error(minutes):
    return HTTPException(
        status_code=status.HTTP_423_LOCKED,
        detail=(
            'حساب شما به دلیل تلاش‌های ناموفق موقتاً قفل شده است. '
            f'حدود {minutes} دقیقه‌ی دیگر دوباره تلاش کنید.'
        ),
    )


@router.post(
    '/login',
    response_model=LoginResponse,
    summary='ورود و دریافت توکن JWT',
    description='نام کاربری و رمز عبور را وارد کنید و توکن دسترسی بگیرید.',
)
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    username = (form_data.username or '').strip()
    user = (
        User.objects.select_related('department')
        .filter(username__iexact=username)
        .first()
    )

    if user is None:
        raise _invalid_credentials()

    if services.is_locked_out(user):
        raise _locked_error(services.lockout_remaining_minutes(user))

    if not user.check_password(form_data.password):
        services.register_failed_login(user)
        if services.is_locked_out(user):
            raise _locked_error(services.lockout_remaining_minutes(user))
        raise _invalid_credentials()

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='حساب کاربری شما غیرفعال شده است.',
        )

    services.reset_failed_logins(user)
    user.last_login = timezone.now()
    user.save(update_fields=['last_login'])

    token, expires_at = create_access_token(user)
    return {
        'access_token': token,
        'token_type': 'bearer',
        'expires_in': settings.API_TOKEN_MINUTES * 60,
        'expires_at': expires_at,
        'user': serializers.user_detail(user),
    }


@router.get(
    '/me',
    response_model=UserOut,
    summary='پروفایل کاربر جاری',
)
def me(current_user: User = Depends(get_current_user)):
    return serializers.user_detail(current_user)


@router.post(
    '/change-password',
    response_model=Message,
    summary='تغییر رمز عبور خود',
)
def change_password(
    payload: PasswordChangeIn,
    current_user: User = Depends(get_current_user),
):
    if not current_user.check_password(payload.old_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='رمز عبور فعلی درست نیست.',
        )

    try:
        validate_password(payload.new_password, current_user)
    except DjangoValidationError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='؛ '.join(error.messages),
        )

    current_user.set_password(payload.new_password)
    current_user.save(update_fields=['password'])
    return {'detail': 'رمز عبور با موفقیت تغییر کرد.'}


@router.post(
    '/logout',
    response_model=Message,
    summary='خروج (سمت کلاینت)',
    description='توکن JWT بدون حالت است؛ کافی است توکن را در کلاینت پاک کنید.',
)
def logout(current_user: User = Depends(get_current_user)):
    return {'detail': 'از حساب خارج شدید. توکن را در کلاینت پاک کنید.'}
