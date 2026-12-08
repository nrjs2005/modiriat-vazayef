from datetime import timedelta

from django import forms
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    PasswordResetForm,
    SetPasswordForm,
    UserCreationForm,
)
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.departments.models import Department

from .models import User

# بعد از این تعداد تلاش ناموفق، حساب موقتاً قفل می‌شود.
MAX_FAILED_LOGIN_ATTEMPTS = 5
# مدت قفل شدن حساب (دقیقه)
LOGIN_LOCKOUT_MINUTES = 15


def _style_fields(form):
    """ظاهر Bootstrap را به همه‌ی فیلدهای فرم اضافه می‌کند."""
    for field in form.fields.values():
        widget = field.widget
        if isinstance(widget, forms.Select):
            widget.attrs.setdefault('class', 'form-select')
        elif isinstance(widget, forms.CheckboxInput):
            widget.attrs.setdefault('class', 'form-check-input')
        else:
            widget.attrs.setdefault('class', 'form-control')


class SignupForm(UserCreationForm):
    """فرم ثبت‌نام؛ نقش کاربر همیشه «کارمند» است و از فرم قابل انتخاب نیست."""

    full_name = forms.CharField(label='نام و نام خانوادگی', max_length=150)
    email = forms.EmailField(label='ایمیل', required=False)
    phone = forms.CharField(label='شماره تماس', max_length=20, required=False)
    department = forms.ModelChoiceField(
        label='واحد سازمانی',
        queryset=Department.objects.all(),
        required=False,
        empty_label='— انتخاب کنید —',
    )

    class Meta:
        model = User
        fields = ('username', 'full_name', 'email', 'phone', 'department')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style_fields(self)

        self.fields['username'].help_text = 'فقط حروف انگلیسی، عدد و نویسه‌های @ . + - _'
        self.fields['password1'].help_text = 'حداقل ۸ کاراکتر و نه کاملاً عددی.'
        self.fields['password2'].help_text = ''

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.EMPLOYEE
        if commit:
            user.save()
        return user


class LockoutAuthenticationForm(AuthenticationForm):
    """فرم ورود؛ اگر حساب موقتاً قفل شده باشد، اجازه‌ی ورود نمی‌دهد."""

    def confirm_login_allowed(self, user):
        now = timezone.now()
        if user.locked_until and user.locked_until > now:
            remaining = user.locked_until - now
            minutes = max(1, int(remaining.total_seconds() // 60) + 1)
            raise ValidationError(
                'حساب شما به دلیل تلاش‌های ناموفق موقتاً قفل شده است. '
                f'حدود {minutes} دقیقه‌ی دیگر دوباره تلاش کنید.',
                code='locked',
            )
        return super().confirm_login_allowed(user)


class StyledPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style_fields(self)


class StyledPasswordResetForm(PasswordResetForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style_fields(self)


class StyledSetPasswordForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style_fields(self)
