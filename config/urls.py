"""آدرس‌های اصلی پروژه.

هر اپ آدرس‌های خودش را دارد؛ اینجا فقط وصلشان می‌کنیم.
"""

from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('apps.accounts.urls')),
    path('tasks/', include('apps.tasks.urls')),

    # ریشه‌ی سایت به لیست وظایف می‌رود
    path('', RedirectView.as_view(pattern_name='tasks:task_list', permanent=False)),
]
