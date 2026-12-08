from datetime import timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.departments.models import Department

from . import services
from .models import Task


class BaseTaskTestCase(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name='IT')
        self.manager = User.objects.create_user(
            'manager', password='Zx9!pass123',
            role=User.Role.MANAGER, department=self.department,
        )
        self.employee = User.objects.create_user(
            'employee', password='Zx9!pass123',
            role=User.Role.EMPLOYEE, department=self.department,
        )
        self.other = User.objects.create_user(
            'other', password='Zx9!pass123',
            role=User.Role.EMPLOYEE, department=self.department,
        )
        self.task = Task.objects.create(
            title='Write report',
            created_by=self.manager,
            assignee=self.employee,
            department=self.department,
        )


class AssignTaskTests(BaseTaskTestCase):
    def test_employee_cannot_assign(self):
        with self.assertRaises(PermissionDenied):
            services.assign_task(task=self.task, assignee=self.other, by_user=self.employee)

    def test_manager_can_assign(self):
        services.assign_task(task=self.task, assignee=self.other, by_user=self.manager)
        self.task.refresh_from_db()
        self.assertEqual(self.task.assignee, self.other)

    def test_cannot_assign_closed_task(self):
        self.task.status = Task.Status.DONE
        self.task.save()
        with self.assertRaises(ValidationError):
            services.assign_task(task=self.task, assignee=self.other, by_user=self.manager)


class ChangeStatusTests(BaseTaskTestCase):
    def test_assignee_can_change_status(self):
        services.change_task_status(
            task=self.task, new_status=Task.Status.IN_PROGRESS, by_user=self.employee,
        )
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, Task.Status.IN_PROGRESS)

    def test_other_employee_cannot_change_status(self):
        with self.assertRaises(PermissionDenied):
            services.change_task_status(
                task=self.task, new_status=Task.Status.DONE, by_user=self.other,
            )

    def test_invalid_status_rejected(self):
        with self.assertRaises(ValidationError):
            services.change_task_status(
                task=self.task, new_status='not-a-status', by_user=self.manager,
            )


class TaskListAccessTests(BaseTaskTestCase):
    def setUp(self):
        super().setUp()
        self.other_task = Task.objects.create(
            title='Secret task',
            created_by=self.manager,
            assignee=self.other,
            department=self.department,
        )

    def test_anonymous_user_redirected_to_login(self):
        response = self.client.get(reverse('tasks:task_list'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('accounts:login'), response['Location'])

    def test_employee_sees_only_own_tasks(self):
        self.client.force_login(self.employee)
        response = self.client.get(reverse('tasks:task_list'))
        self.assertContains(response, 'Write report')
        self.assertNotContains(response, 'Secret task')

    def test_manager_sees_all_tasks(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse('tasks:task_list'))
        self.assertContains(response, 'Write report')
        self.assertContains(response, 'Secret task')


class TaskDetailAccessTests(BaseTaskTestCase):
    def setUp(self):
        super().setUp()
        self.other_task = Task.objects.create(
            title='Secret task',
            created_by=self.manager,
            assignee=self.other,
            department=self.department,
        )

    def test_assignee_can_open_task(self):
        self.client.force_login(self.employee)
        response = self.client.get(reverse('tasks:task_detail', args=[self.task.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Write report')

    def test_employee_cannot_open_others_task(self):
        self.client.force_login(self.employee)
        response = self.client.get(reverse('tasks:task_detail', args=[self.other_task.pk]))
        self.assertEqual(response.status_code, 403)


class TaskCreateTests(BaseTaskTestCase):
    def test_employee_cannot_create_task(self):
        self.client.force_login(self.employee)
        response = self.client.get(reverse('tasks:task_create'))
        self.assertEqual(response.status_code, 403)

    def test_manager_can_create_task(self):
        self.client.force_login(self.manager)
        response = self.client.post(reverse('tasks:task_create'), {
            'title': 'New task',
            'description': 'Some description',
            'priority': 'high',
            'due_date': (timezone.localdate() + timedelta(days=3)).isoformat(),
            'department': self.department.pk,
            'assignee': self.employee.pk,
        })
        self.assertEqual(response.status_code, 302)
        task = Task.objects.get(title='New task')
        self.assertEqual(task.created_by, self.manager)
        self.assertEqual(task.assignee, self.employee)

    def test_past_due_date_is_rejected(self):
        self.client.force_login(self.manager)
        response = self.client.post(reverse('tasks:task_create'), {
            'title': 'Late task',
            'priority': 'medium',
            'due_date': (timezone.localdate() - timedelta(days=1)).isoformat(),
            'department': self.department.pk,
            'assignee': self.employee.pk,
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Task.objects.filter(title='Late task').exists())


class TaskActionTests(BaseTaskTestCase):
    def test_assignee_can_change_status_by_post(self):
        self.client.force_login(self.employee)
        self.client.post(
            reverse('tasks:task_change_status', args=[self.task.pk]),
            {'new_status': Task.Status.IN_PROGRESS},
        )
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, Task.Status.IN_PROGRESS)

    def test_manager_can_assign_by_post(self):
        self.client.force_login(self.manager)
        self.client.post(
            reverse('tasks:task_assign', args=[self.task.pk]),
            {'assignee': self.other.pk},
        )
        self.task.refresh_from_db()
        self.assertEqual(self.task.assignee, self.other)

    def test_assignee_can_add_comment(self):
        self.client.force_login(self.employee)
        self.client.post(
            reverse('tasks:task_add_comment', args=[self.task.pk]),
            {'body': 'Half of the work is done.'},
        )
        self.assertEqual(self.task.comments.count(), 1)
        self.assertEqual(self.task.comments.first().author, self.employee)

    def test_get_request_cannot_change_status(self):
        self.client.force_login(self.employee)
        response = self.client.get(reverse('tasks:task_change_status', args=[self.task.pk]))
        self.assertEqual(response.status_code, 405)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, Task.Status.TODO)


class HumanResourcesAccessTests(BaseTaskTestCase):
    """کارشناس منابع انسانی: مشاهده‌ی همه‌چیز، بدون تغییر."""

    def setUp(self):
        super().setUp()
        self.hr = User.objects.create_user(
            'hr_user', password='Zx9!pass123',
            role=User.Role.HR, department=self.department,
        )
        self.other_task = Task.objects.create(
            title='Secret task',
            created_by=self.manager,
            assignee=self.other,
            department=self.department,
        )

    def test_hr_sees_all_tasks(self):
        self.client.force_login(self.hr)
        response = self.client.get(reverse('tasks:task_list'))
        self.assertContains(response, 'Write report')
        self.assertContains(response, 'Secret task')

    def test_hr_can_open_any_task(self):
        self.client.force_login(self.hr)
        response = self.client.get(reverse('tasks:task_detail', args=[self.other_task.pk]))
        self.assertEqual(response.status_code, 200)

    def test_hr_detail_is_read_only(self):
        self.client.force_login(self.hr)
        response = self.client.get(reverse('tasks:task_detail', args=[self.task.pk]))
        self.assertNotContains(response, 'ثبت یادداشت')
        self.assertNotContains(response, 'تغییر وضعیت')

    def test_hr_cannot_create_task(self):
        self.client.force_login(self.hr)
        response = self.client.get(reverse('tasks:task_create'))
        self.assertEqual(response.status_code, 403)

    def test_hr_cannot_edit_task(self):
        self.client.force_login(self.hr)
        response = self.client.get(reverse('tasks:task_edit', args=[self.task.pk]))
        self.assertEqual(response.status_code, 403)

    def test_hr_cannot_delete_task(self):
        self.client.force_login(self.hr)
        response = self.client.post(reverse('tasks:task_delete', args=[self.task.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Task.objects.filter(pk=self.task.pk).exists())

    def test_hr_cannot_assign_task(self):
        self.client.force_login(self.hr)
        response = self.client.post(
            reverse('tasks:task_assign', args=[self.task.pk]),
            {'assignee': self.other.pk},
        )
        self.assertEqual(response.status_code, 403)
        self.task.refresh_from_db()
        self.assertEqual(self.task.assignee, self.employee)

    def test_hr_cannot_change_status(self):
        self.client.force_login(self.hr)
        self.client.post(
            reverse('tasks:task_change_status', args=[self.task.pk]),
            {'new_status': Task.Status.DONE},
        )
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, Task.Status.TODO)

    def test_hr_cannot_add_comment(self):
        self.client.force_login(self.hr)
        response = self.client.post(
            reverse('tasks:task_add_comment', args=[self.task.pk]),
            {'body': 'HR note'},
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.task.comments.count(), 0)


class TaskEditDeleteTests(BaseTaskTestCase):
    def test_employee_cannot_edit_task(self):
        self.client.force_login(self.employee)
        response = self.client.get(reverse('tasks:task_edit', args=[self.task.pk]))
        self.assertEqual(response.status_code, 403)

    def test_manager_can_edit_task(self):
        self.client.force_login(self.manager)
        response = self.client.post(reverse('tasks:task_edit', args=[self.task.pk]), {
            'title': 'Updated title',
            'description': 'Updated description',
            'priority': 'urgent',
            'due_date': '',
            'department': self.department.pk,
            'assignee': self.employee.pk,
        })
        self.assertEqual(response.status_code, 302)
        self.task.refresh_from_db()
        self.assertEqual(self.task.title, 'Updated title')
        self.assertEqual(self.task.priority, 'urgent')

    def test_delete_confirmation_does_not_delete(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse('tasks:task_delete', args=[self.task.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Task.objects.filter(pk=self.task.pk).exists())

    def test_manager_can_delete_task(self):
        self.client.force_login(self.manager)
        response = self.client.post(reverse('tasks:task_delete', args=[self.task.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Task.objects.filter(pk=self.task.pk).exists())

    def test_employee_cannot_delete_task(self):
        self.client.force_login(self.employee)
        response = self.client.post(reverse('tasks:task_delete', args=[self.task.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Task.objects.filter(pk=self.task.pk).exists())

class DashboardTests(BaseTaskTestCase):
    def setUp(self):
        super().setUp()
        self.other_task = Task.objects.create(
            title='Other task',
            created_by=self.manager,
            assignee=self.other,
            department=self.department,
        )

    def test_anonymous_is_redirected_to_login(self):
        response = self.client.get(reverse('dashboard'))
        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={reverse('dashboard')}",
            fetch_redirect_response=False,
        )

    def test_employee_sees_only_own_tasks(self):
        self.client.force_login(self.employee)
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'Write report')
        self.assertNotContains(response, 'Other task')
        self.assertEqual(response.context['total'], 1)
        self.assertNotContains(response, reverse('tasks:task_create'))

    def test_manager_sees_all_tasks_and_create_button(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'Write report')
        self.assertContains(response, 'Other task')
        self.assertEqual(response.context['total'], 2)
        self.assertContains(response, reverse('tasks:task_create'))

    def test_hr_sees_all_tasks_without_create_button(self):
        hr = User.objects.create_user(
            'hr_dash', password='Zx9!pass123',
            role=User.Role.HR, department=self.department,
        )
        self.client.force_login(hr)
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'Write report')
        self.assertContains(response, 'Other task')
        self.assertNotContains(response, reverse('tasks:task_create'))

    def test_overdue_task_is_counted(self):
        self.task.due_date = timezone.localdate() - timedelta(days=1)
        self.task.save(update_fields=['due_date'])
        self.client.force_login(self.manager)
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.context['overdue'], 1)
        self.assertContains(response, 'گذشته از مهلت')

class TaskPaginationTests(BaseTaskTestCase):
    def setUp(self):
        super().setUp()
        for index in range(12):
            Task.objects.create(
                title=f'Bulk task {index}',
                created_by=self.manager,
                assignee=self.employee,
                department=self.department,
            )

    def test_first_page_shows_ten_tasks(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse('tasks:task_list'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['page_obj']), 10)
        self.assertEqual(response.context['page_obj'].paginator.count, 13)
        self.assertContains(response, 'از 13 وظیفه')

    def test_second_page_shows_remaining_tasks(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse('tasks:task_list'), {'page': 2})
        self.assertEqual(len(response.context['page_obj']), 3)
        self.assertEqual(response.context['page_obj'].number, 2)
        self.assertEqual(response.context['page_obj'].start_index(), 11)

    def test_invalid_page_falls_back_to_last_page(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse('tasks:task_list'), {'page': 99})
        self.assertEqual(response.context['page_obj'].number, 2)

    def test_filters_are_kept_in_pagination_links(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse('tasks:task_list'), {'status': 'todo'})
        self.assertContains(response, 'status=todo')
        self.assertContains(response, 'page=2')

    def test_employee_sees_only_own_task_count(self):
        Task.objects.create(
            title='Someone else task',
            created_by=self.manager,
            assignee=self.other,
            department=self.department,
        )
        self.client.force_login(self.employee)
        response = self.client.get(reverse('tasks:task_list'))
        self.assertEqual(response.context['page_obj'].paginator.count, 13)
        self.assertNotContains(response, 'Someone else task')
