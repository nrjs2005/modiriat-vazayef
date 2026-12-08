from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """کاربر سامانه؛ می‌تواند کارمند، مدیر واحد یا مدیر سامانه باشد."""

    class Role(models.TextChoices):
        ADMIN = 'admin', 'مدیر سامانه'
        HR = 'hr', 'کارشناس منابع انسانی'
        MANAGER = 'manager', 'مدیر واحد'
        EMPLOYEE = 'employee', 'کارمند'

    full_name = models.CharField('نام و نام خانوادگی', max_length=150, blank=True)
    role = models.CharField(
        'نقش',
        max_length=20,
        choices=Role.choices,
        default=Role.EMPLOYEE,
    )
    phone = models.CharField('شماره تماس', max_length=20, blank=True)
    department = models.ForeignKey(
        'departments.Department',
        verbose_name='واحد سازمانی',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='members',
    )
    failed_login_attempts = models.PositiveSmallIntegerField(
        'تلاش‌های ناموفق ورود',
        default=0,
    )
    locked_until = models.DateTimeField(
        'قفل‌شده تا',
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = 'کاربر'
        verbose_name_plural = 'کاربران'
        ordering = ['full_name', 'username']

    def __str__(self):
        return self.full_name or self.username

    @property
    def is_manager(self):
        """آیا این کاربر اجازه‌ی ساخت، ویرایش و تخصیص وظیفه دارد؟"""
        return self.role in {self.Role.ADMIN, self.Role.MANAGER}

    @property
    def can_view_all_tasks(self):
        """آیا این کاربر همه‌ی وظایف را می‌بیند؟ (مدیر یا کارشناس منابع انسانی)"""
        return self.role in {self.Role.ADMIN, self.Role.HR, self.Role.MANAGER}
