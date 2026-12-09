"""ساخت و بررسی توکن JWT برای API."""

from datetime import timedelta

import jwt
from django.conf import settings
from django.utils import timezone
from fastapi import HTTPException, status

_AUTH_HEADER = {'WWW-Authenticate': 'Bearer'}


def create_access_token(user):
    """برای کاربر یک توکن دسترسی می‌سازد و زمان انقضای آن را برمی‌گرداند."""
    now = timezone.now()
    expires_at = now + timedelta(minutes=settings.API_TOKEN_MINUTES)
    payload = {
        'sub': str(user.pk),
        'username': user.username,
        'role': user.role,
        'iat': int(now.timestamp()),
        'exp': int(expires_at.timestamp()),
    }
    token = jwt.encode(
        payload,
        settings.API_JWT_SECRET,
        algorithm=settings.API_JWT_ALGORITHM,
    )
    return token, expires_at


def decode_access_token(token):
    """توکن را بررسی می‌کند؛ در صورت نامعتبر/منقضی بودن خطای ۴۰۱ می‌دهد."""
    try:
        return jwt.decode(
            token,
            settings.API_JWT_SECRET,
            algorithms=[settings.API_JWT_ALGORITHM],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='توکن منقضی شده است. دوباره وارد شوید.',
            headers=_AUTH_HEADER,
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='توکن نامعتبر است. دوباره وارد شوید.',
            headers=_AUTH_HEADER,
        )
