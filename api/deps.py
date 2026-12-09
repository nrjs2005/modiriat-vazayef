"""وابستگی‌های مشترک FastAPI: کاربر جاری و بررسی نقش."""

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from apps.accounts.models import User

from .security import decode_access_token

_AUTH_HEADER = {'WWW-Authenticate': 'Bearer'}

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl='/api/auth/login',
    description='توکن دریافتی از «ورود» را اینجا وارد کنید.',
)


def get_current_user(token: str = Depends(oauth2_scheme)) -> User:
    """توکن JWT را می‌خواند و کاربر فعال مربوط به آن را برمی‌گرداند."""
    payload = decode_access_token(token)

    try:
        user_id = int(payload.get('sub'))
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='توکن نامعتبر است. دوباره وارد شوید.',
            headers=_AUTH_HEADER,
        )

    user = User.objects.select_related('department').filter(pk=user_id).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='کاربر مربوط به این توکن پیدا نشد.',
            headers=_AUTH_HEADER,
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='حساب کاربری شما غیرفعال شده است.',
        )
    return user


def require_roles(*roles):
    """وابستگی‌ای می‌سازد که فقط نقش‌های مشخص‌شده اجازه‌ی عبور دارند."""

    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.is_superuser or current_user.role in roles:
            return current_user
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='شما به این بخش دسترسی ندارید.',
        )

    return dependency
