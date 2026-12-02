from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect, render

from .forms import SignupForm


def signup(request):
    """ثبت‌نام کاربر جدید؛ بعد از ساخت حساب، کاربر خودکار وارد می‌شود."""
    if request.user.is_authenticated:
        return redirect('tasks:task_list')

    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'حساب شما ساخته شد. خوش آمدید!')
            return redirect('tasks:task_list')
    else:
        form = SignupForm()

    return render(request, 'registration/signup.html', {'form': form})
