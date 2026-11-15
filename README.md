# سامانه مدیریت و تخصیص وظایف کارکنان

پروژه‌ی آموزشی با **Python 3.15** و **Django 6.1.3** و پایگاه داده **SQLite**.

## اجرای پروژه در ویندوز

نیازی به فعال‌سازی محیط مجازی نیست؛ کافی است با مسیر مستقیم پایتون داخل `.venv` دستور را اجرا کنید:

```powershell
.venv\Scripts\python.exe manage.py runserver
```

سپس در مرورگر باز کنید:

- برنامه: http://127.0.0.1:8000
- پنل مدیریت: http://127.0.0.1:8000/admin

## دستورهای پرکاربرد

| کار | دستور |
|---|---|
| اجرای سرور | `.venv\Scripts\python.exe manage.py runserver` |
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
├── config/            # تنظیمات کلی پروژه
├── templates/         # قالب‌های HTML
├── static/            # CSS / JS / تصویر
├── media/             # فایل‌های آپلودی (در گیت نیست)
└── db.sqlite3         # پایگاه داده (در گیت نیست)
```

## نکته‌ی بکاپ

کل داده‌ها در فایل `db.sqlite3` است. برای پشتیبان‌گیری، همین فایل را کپی کنید.
