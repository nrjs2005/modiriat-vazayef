"""منطق مشترک حساب کاربری.

قفل ورود هم در وب (فرم ورود) و هم در API استفاده می‌شود؛ به همین دلیل
یک‌جا نوشته شده تا رفتار هر دو کاملاً یکسان بماند.
"""

from datetime import timedelta

from django.utils import timezone

# بعد از این تعداد تلاش ناموفق، حساب موقتاً قفل می‌شود.
MAX_FAILED_LOGIN_ATTEMPTS = 5
# مدت قفل شدن حساب (دقیقه)
LOGIN_LOCKOUT_MINUTES = 15


def is_locked_out(user, *, now=None):
    """آیا حساب کاربر در این لحظه قفل است؟"""
    now = now or timezone.now()
    return bool(user.locked_until and user.locked_until > now)


def lockout_remaining_minutes(user, *, now=None):
    """چند دقیقه تا پایان قفل باقی مانده است؟ (حداقل ۱ دقیقه)"""
    now = now or timezone.now()
    if not user.locked_until or user.locked_until <= now:
        return 0
    remaining = user.locked_until - now
    return max(1, int(remaining.total_seconds() // 60) + 1)


def register_failed_login(user, *, now=None):
    """یک تلاش ناموفق ثبت می‌کند و در صورت رسیدن به سقف، حساب را قفل می‌کند.

    خروجی: آیا حساب بعد از این تلاش قفل شد؟
    """
    now = now or timezone.now()
    if is_locked_out(user, now=now):
        return True

    user.failed_login_attempts += 1
    updated_fields = ['failed_login_attempts']

    if user.failed_login_attempts >= MAX_FAILED_LOGIN_ATTEMPTS:
        user.failed_login_attempts = 0
        user.locked_until = now + timedelta(minutes=LOGIN_LOCKOUT_MINUTES)
        updated_fields.append('locked_until')

    user.save(update_fields=updated_fields)
    return is_locked_out(user, now=now)


def reset_failed_logins(user):
    """پس از ورود موفق، شمارنده‌ی تلاش‌ها و قفل را پاک می‌کند."""
    if user.failed_login_attempts or user.locked_until:
        user.failed_login_attempts = 0
        user.locked_until = None
        user.save(update_fields=['failed_login_attempts', 'locked_until'])
