# سامانه مدیریت و تخصیص وظایف کارکنان

پروژه‌ی آموزشی با **Python 3.15**، **Django 6.1.3**، **FastAPI** و پایگاه داده **SQLite**.

## امکانات فعلی

- ثبت‌نام و ورود کاربران (نقش پیش‌فرض: کارمند)
- چهار نقش: مدیر سامانه، کارشناس منابع انسانی، مدیر واحد، کارمند
- داشبورد با آمار کلی، پیشرفت، مهلت‌های نزدیک و گذشته، بار کاری و وضعیت واحدها
- لیست وظایف با فیلتر وضعیت/اولویت، جستجو و صفحه‌بندی (۱۰ وظیفه در هر صفحه)
- ساخت، ویرایش و حذف وظیفه (فقط مدیر سامانه و مدیر واحد)
- تخصیص وظیفه به کارمند
- تغییر وضعیت وظیفه و ثبت یادداشت
- کنترل دسترسی در سمت سرور (کارمند فقط وظایف خودش را می‌بیند)
- تغییر رمز عبور توسط خود کاربر
- بازیابی رمز عبور با لینک ایمیلی
- قفل موقت حساب بعد از ۵ تلاش ناموفق ورود (۱۵ دقیقه)
- **REST API با FastAPI** روی همان دیتابیس و مدل‌های Django
- **احراز هویت JWT** و سطح دسترسی چهار نقش
- **Swagger UI** برای مشاهده و تست APIها
- ۱۴۳ تست خودکار (۶۸ تست وب + ۷۵ تست API)

## نقش‌ها و دسترسی‌ها

| کار | مدیر سامانه | کارشناس منابع انسانی | مدیر واحد | کارمند |
|---|---|---|---|---|
| دیدن همه‌ی وظایف | ✅ | ✅ (فقط مشاهده) | ✅ | فقط وظایف خودش |
| ساخت/ویرایش/حذف وظیفه | ✅ | ❌ | ✅ | ❌ |
| تخصیص وظیفه | ✅ | ❌ | ✅ | ❌ |
| تغییر وضعیت | ✅ | ❌ | ✅ | فقط وظیفه‌ی خودش |
| ثبت یادداشت | ✅ | ❌ | ✅ | فقط وظیفه‌ی خودش |

## آدرس‌های اصلی

| آدرس | توضیح |
|---|---|
| `/` | هدایت به داشبورد |
| `/dashboard/` | داشبورد |
| `/tasks/` | لیست وظایف |
| `/tasks/create/` | ساخت وظیفه |
| `/tasks/<شماره>/` | جزئیات وظیفه |
| `/accounts/login/` | ورود |
| `/accounts/signup/` | ثبت‌نام |
| `/accounts/password-change/` | تغییر رمز عبور |
| `/accounts/password-reset/` | فراموشی رمز عبور |
| `/admin/` | پنل مدیریت |

## مستندات API (FastAPI)

API روی همان دیتابیس و همان مدل‌های Django اجرا می‌شود و وب‌سایت فعلی دست‌نخورده است.
هر دو با یک سرور ASGI بالا می‌آیند:

```powershell
.venv\Scripts\python.exe -m uvicorn config.asgi:application --host 127.0.0.1 --port 8000
```

| آدرس | توضیح |
|---|---|
| `/api/docs` | **Swagger UI** (مشاهده و تست APIها) |
| `/api/redoc` | مستندات ReDoc |
| `/api/openapi.json` | اسکیمای OpenAPI |
| `/api/health` | بررسی سلامت سرویس |

### ورود به API (JWT)

**روش اول — در Swagger:**

1. وارد `/api/docs` شوید.
2. دکمه‌ی **Authorize** را بزنید.
3. نام کاربری و رمز عبور خود را وارد کنید (مثلاً `admin` / `Admin@1404`).
4. دکمه‌ی Authorize را تأیید کنید؛ Swagger خودش توکن را از `/api/auth/login` می‌گیرد
   و به همه‌ی درخواست‌ها اضافه می‌کند.

**روش دوم — برای کلاینت‌های API (curl، موبایل، فرانت‌اند):**

1. `POST /api/auth/login` را با `username` و `password` صدا بزنید.
2. مقدار `access_token` را بردارید.
3. در هر درخواست هدر `Authorization: Bearer <access_token>` را بفرستید.
4. توکن پیش‌فرض ۶۰ دقیقه اعتبار دارد.

```powershell
curl -X POST http://127.0.0.1:8000/api/auth/login `
  -d "username=admin&password=Admin@1404"
```

### مسیرهای اصلی API

| متد | آدرس | دسترسی |
|---|---|---|
| POST | `/api/auth/login` | عمومی |
| GET | `/api/auth/me` | کاربر واردشده |
| POST | `/api/auth/change-password` | کاربر واردشده |
| GET/POST | `/api/users` | مشاهده: ادمین/HR/مدیر واحد — ساخت: ادمین |
| GET/PATCH/DELETE | `/api/users/{id}` | طبق ماتریس نقش‌ها |
| GET/POST | `/api/departments` | مشاهده: همه — ساخت: ادمین |
| GET/PATCH/DELETE | `/api/departments/{id}` | مشاهده: همه — ویرایش/حذف: ادمین |
| GET/POST | `/api/tasks` | مشاهده: طبق نقش — ساخت: ادمین/مدیر واحد |
| GET/PATCH/DELETE | `/api/tasks/{id}` | طبق نقش |
| POST | `/api/tasks/{id}/assign` | ادمین/مدیر واحد |
| POST | `/api/tasks/{id}/status` | مدیر یا مسئول وظیفه |
| GET/POST | `/api/tasks/{id}/comments` | مشاهده: طبق نقش — ثبت: مدیر/مسئول وظیفه |
| GET | `/api/dashboard` | کاربر واردشده |
| GET | `/api/meta/choices` | کاربر واردشده |

حذف کاربر به صورت **غیرفعال‌سازی** انجام می‌شود تا سوابق وظایف و یادداشت‌ها حفظ شود.
پاسخ لیست‌ها استاندارد است: `items`، `total`، `page`، `page_size`، `pages`.

## ایمیل در حالت توسعه

در `config/settings.py` از `console.EmailBackend` استفاده می‌شود؛ یعنی ایمیل بازیابی رمز
به‌جای ارسال واقعی، در ترمینال سرور چاپ می‌شود و می‌توانید لینک را از آنجا بردارید.
برای ارسال واقعی، تنظیمات SMTP را در بخش `MAILERS` قرار دهید.


## اجرای پروژه در ویندوز

برای اجرای **هم‌زمان وب و API** از uvicorn استفاده کنید (پیشنهاد اصلی):

```powershell
.venv\Scripts\python.exe -m uvicorn config.asgi:application --host 127.0.0.1 --port 8000
```

اگر فقط می‌خواهید وب‌سایت Django را ببینید، این هم کار می‌کند:

```powershell
.venv\Scripts\python.exe manage.py runserver
```

سپس در مرورگر باز کنید:

- برنامه: http://127.0.0.1:8000
- مستندات API: http://127.0.0.1:8000/api/docs
- پنل مدیریت: http://127.0.0.1:8000/admin

## دستورهای پرکاربرد

| کار | دستور |
|---|---|
| اجرای وب + API | `.venv\Scripts\python.exe -m uvicorn config.asgi:application --host 127.0.0.1 --port 8000` |
| اجرای فقط وب | `.venv\Scripts\python.exe manage.py runserver` |
| اجرای همه‌ی تست‌ها | `.venv\Scripts\python.exe manage.py test` |
| ساخت فایل مهاجرت | `.venv\Scripts\python.exe manage.py makemigrations` |
| اجرای مهاجرت‌ها | `.venv\Scripts\python.exe manage.py migrate` |
| ساخت کاربر مدیر | `.venv\Scripts\python.exe manage.py createsuperuser` |
| بررسی سلامت پروژه | `.venv\Scripts\python.exe manage.py check` |
| ساخت اپ جدید | `.venv\Scripts\python.exe manage.py startapp نام_اپ` |

## ساختار پوشه‌ها

```
.
├── manage.py          # نقطه‌ی ورود دستورهای Django
├── requirements.txt   # فهرست کتابخانه‌ها
├── config/            # تنظیمات کلی پروژه و اتصال ASGI
├── api/               # اپ FastAPI (روترها، اسکیماها، JWT، تست‌ها)
├── apps/              # اپ‌های Django (accounts، departments، tasks)
├── templates/         # قالب‌های HTML
├── static/            # CSS / JS / تصویر
├── media/             # فایل‌های آپلودی (در گیت نیست)
└── db.sqlite3         # پایگاه داده (در گیت نیست)
```

## نکته‌ی بکاپ

کل داده‌ها در فایل `db.sqlite3` است. برای پشتیبان‌گیری، همین فایل را کپی کنید.
