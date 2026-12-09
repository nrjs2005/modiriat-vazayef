"""تست‌های API وظایف، تخصیص، وضعیت، یادداشت و داشبورد."""

from datetime import timedelta

from django.utils import timezone

from apps.tasks.models import Comment, Task
from api.tests.base import PASSWORD, ApiTestCase


class TaskApiTests(ApiTestCase):
    def test_employee_sees_only_own_tasks(self):
        response = self.api.get('/api/tasks', headers=self.auth('employee'))
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body['total'], 1)
        self.assertEqual(body['items'][0]['title'], 'وظیفه آزمایشی')

    def test_hr_manager_and_admin_see_all_tasks(self):
        for role in ('admin', 'hr', 'manager'):
            response = self.api.get('/api/tasks', headers=self.auth(role))
            self.assertEqual(response.status_code, 200, role)
            self.assertEqual(response.json()['total'], 2, role)

    def test_employee_cannot_open_other_task(self):
        response = self.api.get(
            f'/api/tasks/{self.other_task.pk}',
            headers=self.auth('employee'),
        )
        self.assertEqual(response.status_code, 403)

    def test_hr_can_open_any_task(self):
        response = self.api.get(
            f'/api/tasks/{self.other_task.pk}',
            headers=self.auth('hr'),
        )
        self.assertEqual(response.status_code, 200)

    def test_task_filters(self):
        Task.objects.create(
            title='وظیفه انجام‌شده',
            created_by=self.manager,
            assignee=self.employee,
            department=self.department,
            status=Task.Status.DONE,
        )
        response = self.api.get(
            '/api/tasks',
            params={'status': 'done'},
            headers=self.auth('employee'),
        )
        self.assertEqual(response.json()['total'], 1)
        self.assertEqual(response.json()['items'][0]['title'], 'وظیفه انجام‌شده')

    def test_invalid_status_filter_is_rejected(self):
        response = self.api.get(
            '/api/tasks',
            params={'status': 'nope'},
            headers=self.auth('admin'),
        )
        self.assertEqual(response.status_code, 400)

    def test_overdue_filter(self):
        Task.objects.create(
            title='وظیفه عقب‌افتاده',
            created_by=self.manager,
            assignee=self.employee,
            department=self.department,
            due_date=timezone.localdate() - timedelta(days=2),
        )
        response = self.api.get(
            '/api/tasks',
            params={'overdue': 'true'},
            headers=self.auth('employee'),
        )
        self.assertEqual(response.json()['total'], 1)

    def test_pagination(self):
        for index in range(12):
            Task.objects.create(
                title=f'Bulk task {index}',
                created_by=self.manager,
                assignee=self.employee,
                department=self.department,
            )

        first = self.api.get('/api/tasks', headers=self.auth('employee')).json()
        self.assertEqual(first['total'], 13)
        self.assertEqual(len(first['items']), 10)
        self.assertEqual(first['pages'], 2)

        second = self.api.get(
            '/api/tasks',
            params={'page': 2},
            headers=self.auth('employee'),
        ).json()
        self.assertEqual(len(second['items']), 3)
        self.assertEqual(second['page'], 2)

    def test_manager_can_create_task(self):
        response = self.api.post(
            '/api/tasks',
            json={
                'title': 'وظیفه تازه',
                'description': 'توضیح',
                'priority': 'high',
                'assignee_id': self.employee.pk,
            },
            headers=self.auth('manager'),
        )
        self.assertEqual(response.status_code, 201, response.text)
        body = response.json()
        self.assertEqual(body['priority'], 'high')
        self.assertEqual(body['assignee']['username'], 'api_employee')
        self.assertEqual(body['department']['id'], self.department.pk)

    def test_employee_and_hr_cannot_create_task(self):
        for role in ('employee', 'hr'):
            response = self.api.post(
                '/api/tasks',
                json={'title': 'وظیفه غیرمجاز'},
                headers=self.auth(role),
            )
            self.assertEqual(response.status_code, 403, role)

    def test_past_due_date_is_rejected(self):
        response = self.api.post(
            '/api/tasks',
            json={
                'title': 'وظیفه قدیمی',
                'due_date': (timezone.localdate() - timedelta(days=1)).isoformat(),
            },
            headers=self.auth('manager'),
        )
        self.assertEqual(response.status_code, 400)

    def test_inactive_assignee_is_rejected(self):
        self.outsider.is_active = False
        self.outsider.save(update_fields=['is_active'])

        response = self.api.post(
            '/api/tasks',
            json={'title': 'وظیفه', 'assignee_id': self.outsider.pk},
            headers=self.auth('manager'),
        )
        self.assertEqual(response.status_code, 400)

    def test_manager_can_update_task(self):
        response = self.api.patch(
            f'/api/tasks/{self.task.pk}',
            json={'title': 'عنوان تازه', 'priority': 'urgent'},
            headers=self.auth('manager'),
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body['title'], 'عنوان تازه')
        self.assertEqual(body['priority_display'], 'فوری')

    def test_employee_cannot_update_task(self):
        response = self.api.patch(
            f'/api/tasks/{self.task.pk}',
            json={'title': 'تغییر غیرمجاز'},
            headers=self.auth('employee'),
        )
        self.assertEqual(response.status_code, 403)

    def test_manager_can_assign_task(self):
        response = self.api.post(
            f'/api/tasks/{self.task.pk}/assign',
            json={'assignee_id': self.outsider.pk},
            headers=self.auth('manager'),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['assignee']['username'], 'api_outsider')

    def test_employee_cannot_assign_task(self):
        response = self.api.post(
            f'/api/tasks/{self.task.pk}/assign',
            json={'assignee_id': self.outsider.pk},
            headers=self.auth('employee'),
        )
        self.assertEqual(response.status_code, 403)

    def test_closed_task_cannot_be_reassigned(self):
        self.task.status = Task.Status.DONE
        self.task.save(update_fields=['status'])

        response = self.api.post(
            f'/api/tasks/{self.task.pk}/assign',
            json={'assignee_id': self.outsider.pk},
            headers=self.auth('manager'),
        )
        self.assertEqual(response.status_code, 400)

    def test_assignee_can_change_status(self):
        response = self.api.post(
            f'/api/tasks/{self.task.pk}/status',
            json={'status': 'in_progress'},
            headers=self.auth('employee'),
        )
        self.assertEqual(response.status_code, 200)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, Task.Status.IN_PROGRESS)

    def test_employee_cannot_change_other_task_status(self):
        response = self.api.post(
            f'/api/tasks/{self.task.pk}/status',
            json={'status': 'done'},
            headers=self.auth('outsider'),
        )
        self.assertEqual(response.status_code, 403)

    def test_hr_cannot_change_status(self):
        response = self.api.post(
            f'/api/tasks/{self.task.pk}/status',
            json={'status': 'done'},
            headers=self.auth('hr'),
        )
        self.assertEqual(response.status_code, 403)

    def test_invalid_status_is_rejected(self):
        response = self.api.post(
            f'/api/tasks/{self.task.pk}/status',
            json={'status': 'whatever'},
            headers=self.auth('admin'),
        )
        self.assertEqual(response.status_code, 422)

    def test_assignee_can_comment_on_own_task(self):
        response = self.api.post(
            f'/api/tasks/{self.task.pk}/comments',
            json={'body': 'پیشرفت خوبی داشتیم.'},
            headers=self.auth('employee'),
        )
        self.assertEqual(response.status_code, 201, response.text)

        listing = self.api.get(
            f'/api/tasks/{self.task.pk}/comments',
            headers=self.auth('employee'),
        )
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(len(listing.json()), 1)

    def test_other_employee_cannot_comment(self):
        response = self.api.post(
            f'/api/tasks/{self.task.pk}/comments',
            json={'body': 'نباید ثبت شود'},
            headers=self.auth('outsider'),
        )
        self.assertEqual(response.status_code, 403)

    def test_hr_can_read_but_not_write_comments(self):
        listing = self.api.get(
            f'/api/tasks/{self.task.pk}/comments',
            headers=self.auth('hr'),
        )
        self.assertEqual(listing.status_code, 200)

        response = self.api.post(
            f'/api/tasks/{self.task.pk}/comments',
            json={'body': 'نظر منابع انسانی'},
            headers=self.auth('hr'),
        )
        self.assertEqual(response.status_code, 403)

    def test_empty_comment_is_rejected(self):
        response = self.api.post(
            f'/api/tasks/{self.task.pk}/comments',
            json={'body': '   '},
            headers=self.auth('employee'),
        )
        self.assertEqual(response.status_code, 400)

    def test_manager_can_delete_task_and_comments(self):
        Comment.objects.create(task=self.task, author=self.employee, body='یادداشت')

        response = self.api.delete(
            f'/api/tasks/{self.task.pk}',
            headers=self.auth('manager'),
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Task.objects.filter(pk=self.task.pk).exists())
        self.assertEqual(Comment.objects.filter(task_id=self.task.pk).count(), 0)

    def test_employee_cannot_delete_task(self):
        response = self.api.delete(
            f'/api/tasks/{self.task.pk}',
            headers=self.auth('employee'),
        )
        self.assertEqual(response.status_code, 403)


class DashboardAndMetaApiTests(ApiTestCase):
    def test_employee_dashboard_counts_only_own_tasks(self):
        response = self.api.get('/api/dashboard', headers=self.auth('employee'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['total'], 1)
        self.assertEqual(response.json()['departments'], [])

    def test_manager_dashboard_counts_all_tasks(self):
        response = self.api.get('/api/dashboard', headers=self.auth('manager'))
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body['total'], 2)
        self.assertTrue(body['departments'])

    def test_meta_choices_for_employee(self):
        response = self.api.get('/api/meta/choices', headers=self.auth('employee'))
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(len(body['roles']), 4)
        self.assertEqual(len(body['statuses']), 5)
        self.assertEqual(len(body['priorities']), 4)
        self.assertFalse(body['permissions']['can_manage_tasks'])

    def test_meta_choices_for_admin(self):
        response = self.api.get('/api/meta/choices', headers=self.auth('admin'))
        body = response.json()
        self.assertTrue(body['permissions']['can_manage_users'])
        self.assertTrue(body['permissions']['can_manage_tasks'])

    def test_health_is_public(self):
        self.assertEqual(self.api.get('/api/health').status_code, 200)
        self.assertEqual(self.api.get('/health').status_code, 200)

    def test_pages_require_authentication(self):
        for path in ('/api/tasks', '/api/users', '/api/departments', '/api/dashboard'):
            self.assertEqual(self.api.get(path).status_code, 401, path)
