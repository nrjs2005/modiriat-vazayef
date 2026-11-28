from django.db import models


class Department(models.Model):
    """واحد سازمانی؛ مثل «فناوری اطلاعات» یا «منابع انسانی»."""

    name = models.CharField('نام واحد', max_length=100, unique=True)
    manager = models.ForeignKey(
        'accounts.User',
        verbose_name='مدیر واحد',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='managed_departments',
    )
    description = models.TextField('توضیحات', blank=True)
    created_at = models.DateTimeField('تاریخ ایجاد', auto_now_add=True)

    class Meta:
        verbose_name = 'واحد سازمانی'
        verbose_name_plural = 'واحدهای سازمانی'
        ordering = ['name']

    def __str__(self):
        return self.name
