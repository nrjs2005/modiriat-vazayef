"""آدرس‌های اصلی پروژه.

هر اپ آدرس‌های خودش را دارد؛ اینجا فقط وصلشان می‌کنیم.
"""

from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

from apps.tasks import views as task_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('apps.accounts.urls')),
    path('tasks/', include('apps.tasks.urls')),

    # داشبورد در ریشه‌ی سایت
    path('dashboard/', task_views.dashboard, name='dashboard'),
    path('', RedirectView.as_view(pattern_name='dashboard', permanent=False)),
]
