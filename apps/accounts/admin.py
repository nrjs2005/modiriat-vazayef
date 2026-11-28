from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'full_name', 'role', 'department', 'is_active')
    list_filter = ('role', 'department', 'is_active', 'is_staff')
    search_fields = ('username', 'full_name', 'email', 'phone')
    ordering = ('full_name', 'username')
    fieldsets = UserAdmin.fieldsets + (
        ('اطلاعات سازمانی', {'fields': ('full_name', 'role', 'department', 'phone')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('اطلاعات سازمانی', {'fields': ('full_name', 'role', 'department', 'phone')}),
    )
