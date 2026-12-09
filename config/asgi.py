"""ASGI config: یک سرور برای وب Django و API FastAPI.

مسیرهای `/api/...` (و `/health`) به FastAPI می‌روند و بقیه‌ی مسیرها
مثل قبل توسط Django پاسخ داده می‌شوند.

اجرا در حالت توسعه:
    uvicorn config.asgi:application --host 127.0.0.1 --port 8000
"""

import os

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

from django.conf import settings
from django.core.asgi import get_asgi_application

# اول Django راه‌اندازی می‌شود تا مدل‌ها آماده باشند؛ بعد FastAPI import می‌شود.
django_application = get_asgi_application()

# در حالت DEBUG، فایل‌های static (CSS/JS) هم زیر uvicorn سرو می‌شوند.
if settings.DEBUG:
    from django.contrib.staticfiles.handlers import ASGIStaticFilesHandler

    django_application = ASGIStaticFilesHandler(django_application)

from api.main import app as fastapi_application


class ApplicationRouter:
    """درخواست‌ها را بین Django و FastAPI تقسیم می‌کند."""

    def __init__(self, django_app, fastapi_app):
        self.django_app = django_app
        self.fastapi_app = fastapi_app

    @staticmethod
    def _is_fastapi_path(scope):
        if scope['type'] != 'http':
            return False
        path = scope.get('path', '')
        return (
            path == '/api'
            or path.startswith('/api/')
            or path == '/health'
        )

    async def __call__(self, scope, receive, send):
        # lifespan فقط توسط FastAPI مدیریت می‌شود.
        if scope['type'] == 'lifespan':
            await self.fastapi_app(scope, receive, send)
            return

        app = self.fastapi_app if self._is_fastapi_path(scope) else self.django_app
        await app(scope, receive, send)


application = ApplicationRouter(django_application, fastapi_application)
