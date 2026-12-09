"""اپ FastAPI سامانه مدیریت و تخصیص وظایف.

این اپ روی همان دیتابیس و همان مدل‌های Django کار می‌کند و از طریق
`config.asgi` کنار وب‌سایت Django سرو می‌شود.
"""

import logging
import time

from django.utils import timezone
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .routers import auth, dashboard, departments, meta, tasks, users

logger = logging.getLogger('api.requests')

DESCRIPTION = """
API سامانه‌ی مدیریت و تخصیص وظایف کارکنان.

* روی **همان دیتابیس و مدل‌های Django** کار می‌کند.
* ورود با **JWT**: ابتدا `POST /api/auth/login` را صدا بزنید و توکن بگیرید،
  سپس دکمه‌ی **Authorize** را بزنید و توکن را وارد کنید.
* چهار نقش: مدیر سامانه، منابع انسانی، مدیر واحد و کارمند.
"""

TAGS = [
    {'name': 'احراز هویت', 'description': 'ورود، پروفایل و تغییر رمز'},
    {'name': 'کاربران', 'description': 'CRUD کاربران با رعایت نقش‌ها'},
    {'name': 'واحدهای سازمانی', 'description': 'CRUD واحدها'},
    {'name': 'وظایف', 'description': 'CRUD، تخصیص، وضعیت و یادداشت وظایف'},
    {'name': 'داشبورد', 'description': 'آمار داشبورد بر اساس دسترسی'},
    {'name': 'اطلاعات کمکی', 'description': 'نقش‌ها، وضعیت‌ها و اولویت‌ها'},
    {'name': 'سلامت', 'description': 'بررسی سلامت سرویس'},
]

app = FastAPI(
    title='API سامانه مدیریت و تخصیص وظایف',
    description=DESCRIPTION,
    version='1.0.0',
    docs_url='/api/docs',
    redoc_url='/api/redoc',
    openapi_url='/api/openapi.json',
    openapi_tags=TAGS,
    swagger_ui_oauth2_redirect_url='/api/docs/oauth2-redirect',
    swagger_ui_parameters={'persistAuthorization': True, 'docExpansion': 'none'},
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(departments.router)
app.include_router(tasks.router)
app.include_router(dashboard.router)
app.include_router(meta.router)


@app.middleware('http')
async def log_requests(request: Request, call_next):
    """درخواست‌ها را لاگ می‌کند و زمان پردازش را در هدر پاسخ می‌گذارد."""
    started = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - started) * 1000
    logger.info(
        '%s %s -> %s (%.1f ms)',
        request.method,
        request.url.path,
        response.status_code,
        elapsed_ms,
    )
    response.headers['X-Process-Time-Ms'] = f'{elapsed_ms:.1f}'
    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """پاسخ ۴۲۲ فارسی و خوانا برای خطاهای اعتبارسنجی."""
    errors = [
        {
            'field': '.'.join(str(part) for part in error.get('loc', [])),
            'message': error.get('msg', ''),
        }
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={
            'detail': 'داده‌های ورودی معتبر نیستند. پیام خطاها را بررسی کنید.',
            'errors': errors,
        },
    )


@app.get('/api/health', tags=['سلامت'], summary='بررسی سلامت API')
def health():
    return {
        'status': 'ok',
        'service': 'task-manager-api',
        'time': timezone.now(),
    }


@app.get('/health', include_in_schema=False)
def root_health():
    return {'status': 'ok'}
