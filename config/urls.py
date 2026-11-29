"""آدرس‌های اصلی پروژه.

هر اپ آدرس‌های خودش را دارد؛ اینجا فقط وصلشان می‌کنیم.
"""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('apps.accounts.urls')),
    path('', include('apps.tasks.urls')),
]
