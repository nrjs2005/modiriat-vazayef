from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import services
from .forms import AssignForm, CommentForm, TaskForm
from .models import Comment, Task

# تعداد وظایف در هر صفحه‌ی لیست
TASKS_PER_PAGE = 10


def _get_visible_task(request, pk):
    """وظیفه را می‌خواند و اگر کاربر حق دیدنش را نداشت، خطای ۴۰۳ می‌دهد."""
    task = get_object_or_404(
        Task.objects.select_related('assignee', 'department', 'created_by'),
        pk=pk,
    )
    if not services.can_view_task(request.user, task):
        raise PermissionDenied('شما به این وظیفه دسترسی ندارید.')
    return task


@login_required
def dashboard(request):
    """داشبورد: نمای کلی وظایف بر اساس نقش کاربر."""
    context = services.dashboard_data(request.user)
    return render(request, 'tasks/dashboard.html', context)


@login_required
def task_list(request):
    """لیست وظایف؛ کارمند فقط وظایف خودش را می‌بیند، مدیر همه را."""
    visible = services.visible_tasks(request.user)

    stats = {
        'total': visible.count(),
        'todo': visible.filter(status=Task.Status.TODO).count(),
        'in_progress': visible.filter(status=Task.Status.IN_PROGRESS).count(),
        'done': visible.filter(status=Task.Status.DONE).count(),
        'overdue': sum(1 for task in visible if task.is_overdue),
    }

    tasks = visible

    status = request.GET.get('status', '').strip()
    if status in Task.Status.values:
        tasks = tasks.filter(status=status)

    priority = request.GET.get('priority', '').strip()
    if priority in Task.Priority.values:
        tasks = tasks.filter(priority=priority)

    query = request.GET.get('q', '').strip()
    if query:
        tasks = tasks.filter(
            Q(title__icontains=query) | Q(description__icontains=query)
        )

    paginator = Paginator(tasks, TASKS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get('page'))

    # فیلترهای فعلی را نگه می‌داریم تا لینک صفحه‌ها آن‌ها را از دست ندهد.
    params = request.GET.copy()
    params.pop('page', None)
    base_query = params.urlencode()

    context = {
        'tasks': page_obj,
        'page_obj': page_obj,
        'base_query': base_query,
        'stats': stats,
        'status_choices': Task.Status.choices,
        'priority_choices': Task.Priority.choices,
        'current_status': status,
        'current_priority': priority,
        'query': query,
    }
    return render(request, 'tasks/task_list.html', context)


@login_required
def task_detail(request, pk):
    task = _get_visible_task(request, pk)
    can_comment = request.user.is_manager or task.assignee_id == request.user.id

    context = {
        'task': task,
        'comment_form': CommentForm(),
        'assign_form': AssignForm(initial={'assignee': task.assignee}),
        'can_manage': request.user.is_manager,
        'can_comment': can_comment,
        'can_change_status': can_comment and not task.is_closed,
        'status_choices': Task.Status.choices,
    }
    return render(request, 'tasks/task_detail.html', context)


@login_required
def task_create(request):
    if not request.user.is_manager:
        raise PermissionDenied('فقط مدیر می‌تواند وظیفه بسازد.')
    if request.method == 'POST':
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.created_by = request.user
            if not task.department and task.assignee:
                task.department = task.assignee.department
            task.save()
            messages.success(request, 'وظیفه با موفقیت ساخته شد.')
            return redirect('tasks:task_detail', pk=task.pk)
    else:
        form = TaskForm()

    return render(request, 'tasks/task_form.html', {'form': form})


@login_required
def task_edit(request, pk):
    if not request.user.is_manager:
        raise PermissionDenied('فقط مدیر می‌تواند وظیفه را ویرایش کند.')

    task = _get_visible_task(request, pk)

    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task, allow_past_due=True)
        if form.is_valid():
            form.save()
            messages.success(request, 'تغییرات وظیفه ذخیره شد.')
            return redirect('tasks:task_detail', pk=task.pk)
    else:
        form = TaskForm(instance=task, allow_past_due=True)

    return render(request, 'tasks/task_form.html', {'form': form, 'task': task})


@login_required
def task_delete(request, pk):
    if not request.user.is_manager:
        raise PermissionDenied('فقط مدیر می‌تواند وظیفه را حذف کند.')

    task = _get_visible_task(request, pk)

    if request.method == 'POST':
        title = task.title
        task.delete()
        messages.success(request, f'وظیفه «{title}» حذف شد.')
        return redirect('tasks:task_list')

    return render(request, 'tasks/task_confirm_delete.html', {'task': task})


@login_required
@require_POST
def task_assign(request, pk):
    if not request.user.is_manager:
        raise PermissionDenied('فقط مدیر می‌تواند وظیفه تخصیص دهد.')

    task = _get_visible_task(request, pk)
    form = AssignForm(request.POST)

    if not form.is_valid():
        messages.error(request, 'کاربر انتخاب‌شده معتبر نیست.')
    else:
        try:
            services.assign_task(
                task=task,
                assignee=form.cleaned_data['assignee'],
                by_user=request.user,
            )
        except ValidationError as error:
            messages.error(request, '؛ '.join(error.messages))
        else:
            messages.success(request, 'مسئول انجام وظیفه تغییر کرد.')

    return redirect('tasks:task_detail', pk=task.pk)


@login_required
@require_POST
def task_change_status(request, pk):
    task = _get_visible_task(request, pk)
    new_status = request.POST.get('new_status', '')

    try:
        services.change_task_status(task=task, new_status=new_status, by_user=request.user)
    except (ValidationError, PermissionDenied) as error:
        text = '؛ '.join(error.messages) if hasattr(error, 'messages') else str(error)
        messages.error(request, text)
    else:
        messages.success(request, 'وضعیت وظیفه به‌روزرسانی شد.')

    return redirect('tasks:task_detail', pk=task.pk)


@login_required
@require_POST
def task_add_comment(request, pk):
    task = _get_visible_task(request, pk)
    if not (request.user.is_manager or task.assignee_id == request.user.id):
        raise PermissionDenied('شما اجازه‌ی ثبت یادداشت روی این وظیفه را ندارید.')

    form = CommentForm(request.POST)

    if form.is_valid():
        comment = form.save(commit=False)
        comment.task = task
        comment.author = request.user
        comment.save()
        messages.success(request, 'یادداشت ثبت شد.')
    else:
        messages.error(request, 'متن یادداشت نمی‌تواند خالی باشد.')

    return redirect('tasks:task_detail', pk=task.pk)
