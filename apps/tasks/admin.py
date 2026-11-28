from django.contrib import admin

from .models import Comment, Task


class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0
    readonly_fields = ('created_at',)


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = (
        'title', 'status', 'priority', 'assignee',
        'department', 'due_date', 'is_overdue',
    )
    list_filter = ('status', 'priority', 'department')
    search_fields = ('title', 'description')
    autocomplete_fields = ('created_by', 'assignee')
    date_hierarchy = 'created_at'
    inlines = [CommentInline]

    @admin.display(boolean=True, description='دیرکرد؟')
    def is_overdue(self, obj):
        return obj.is_overdue


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('task', 'author', 'created_at')
    search_fields = ('body',)
