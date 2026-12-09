from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render

from .forms import LockoutAuthenticationForm, SignupForm
from .models import User
from .services import (
    LOGIN_LOCKOUT_MINUTES,
    MAX_FAILED_LOGIN_ATTEMPTS,
    is_locked_out,
    register_failed_login,
    reset_failed_logins,
)


def signup(request):
    """ثبت‌نام کاربر جدید؛ بعد از ساخت حساب، کاربر خودکار وارد می‌شود."""
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'حساب شما ساخته شد. خوش آمدید!')
            return redirect('dashboard')
    else:
        form = SignupForm()

    return render(request, 'registration/signup.html', {'form': form})


class RateLimitedLoginView(LoginView):
    """ورود با محدودیت تلاش ناموفق: بعد از ۵ خطا، حساب ۱۵ دقیقه قفل می‌شود."""

    template_name = 'registration/login.html'
    authentication_form = LockoutAuthenticationForm
    redirect_authenticated_user = True

    def form_invalid(self, form):
        user = User.objects.filter(
            username__iexact=(self.request.POST.get('username') or '').strip(),
        ).first()

        if user:
            register_failed_login(user)

        response = super().form_invalid(form)

        if user and is_locked_out(user):
            response.context_data['lockout_message'] = (
                f'حساب شما به دلیل {MAX_FAILED_LOGIN_ATTEMPTS} تلاش ناموفق موقتاً قفل شد. '
                f'{LOGIN_LOCKOUT_MINUTES} دقیقه‌ی دیگر دوباره تلاش کنید.'
            )
        return response

    def form_valid(self, form):
        user = form.get_user()
        reset_failed_logins(user)
        return super().form_valid(form)
