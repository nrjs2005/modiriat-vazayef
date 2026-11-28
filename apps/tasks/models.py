from django.conf import settings
from django.db import models
from django.utils import timezone


class Task(models.Model):
    """یک وظیفه‌ی کاری که به یک کارمند تخصیص داده می‌شود."""

    class Priority(models.TextChoices):
        LOW = 'low', 'کم'
        MEDIUM = 'medium', 'متوسط'
        HIGH = 'high', 'زیاد'
        URGENT = 'urgent', 'فوری'

    class Status(models.TextChoices):
        TODO = 'todo', 'انجام‌نشده'
        IN_PROGRESS = 'in_progress', 'در حال انجام'
        REVIEW = 'review', 'در انتظار بررسی'
        DONE = 'done', 'انجام‌شده'
        CANCELED = 'canceled', 'لغو‌شده'

    title = models.CharField('عنوان', max_length=200)
    description = models.TextField('توضیحات', blank=True)
    priority = models.CharField(
        'اولویت',
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM,
    )
    status = models.CharField(
        'وضعیت',
        max_length=20,
        choices=Status.choices,
        default=Status.TODO,
    )
    due_date = models.DateField('مهلت انجام', null=True, blank=True)
    department = models.ForeignKey(
        'departments.Department',
        verbose_name='واحد',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tasks',
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name='سازنده',
        on_delete=models.PROTECT,
        related_name='created_tasks',
    )
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name='مسئول انجام',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_tasks',
    )
    created_at = models.DateTimeField('تاریخ ایجاد', auto_now_add=True)
    updated_at = models.DateTimeField('آخرین تغییر', auto_now=True)

    class Meta:
        verbose_name = 'وظیفه'
        verbose_name_plural = 'وظایف'
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    @property
    def is_overdue(self):
        """آیا مهلت وظیفه گذشته و هنوز تمام نشده است؟"""
        if not self.due_date:
            return False
        if self.status in {self.Status.DONE, self.Status.CANCELED}:
            return False
        return self.due_date < timezone.localdate()

    @property
    def is_closed(self):
        """وظیفه‌ی بسته‌شده قابل تغییر یا تخصیص مجدد نیست."""
        return self.status in {self.Status.DONE, self.Status.CANCELED}


class Comment(models.Model):
    """یادداشت یا گزارش پیشرفت روی یک وظیفه."""

    task = models.ForeignKey(
        Task,
        verbose_name='وظیفه',
        on_delete=models.CASCADE,
        related_name='comments',
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name='نویسنده',
        on_delete=models.CASCADE,
        related_name='comments',
    )
    body = models.TextField('متن یادداشت')
    created_at = models.DateTimeField('تاریخ', auto_now_add=True)

    class Meta:
        verbose_name = 'یادداشت'
        verbose_name_plural = 'یادداشت‌ها'
        ordering = ['created_at']

    def __str__(self):
        return f'{self.author} — {self.body[:30]}'
