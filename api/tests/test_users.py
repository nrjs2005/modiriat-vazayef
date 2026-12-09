"""تست‌های API کاربران و ماتریس دسترسی."""

from apps.accounts.models import User
from api.tests.base import PASSWORD, ApiTestCase


class UserApiTests(ApiTestCase):
    def test_admin_sees_all_users(self):
        response = self.api.get('/api/users', headers=self.auth('admin'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['total'], 5)

    def test_hr_can_read_all_users(self):
        response = self.api.get('/api/users', headers=self.auth('hr'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['total'], 5)

    def test_manager_sees_only_own_department(self):
        response = self.api.get('/api/users', headers=self.auth('manager'))
        self.assertEqual(response.status_code, 200)
        usernames = {item['username'] for item in response.json()['items']}
        self.assertEqual(usernames, {'api_admin', 'api_manager', 'api_employee'})

    def test_employee_cannot_list_users(self):
        response = self.api.get('/api/users', headers=self.auth('employee'))
        self.assertEqual(response.status_code, 403)

    def test_employee_can_read_self(self):
        response = self.api.get(
            f'/api/users/{self.employee.pk}',
            headers=self.auth('employee'),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['username'], 'api_employee')

    def test_employee_cannot_read_other_user(self):
        response = self.api.get(
            f'/api/users/{self.outsider.pk}',
            headers=self.auth('employee'),
        )
        self.assertEqual(response.status_code, 403)

    def test_manager_cannot_read_other_department_user(self):
        response = self.api.get(
            f'/api/users/{self.outsider.pk}',
            headers=self.auth('manager'),
        )
        self.assertEqual(response.status_code, 403)

    def test_manager_can_read_own_department_user(self):
        response = self.api.get(
            f'/api/users/{self.employee.pk}',
            headers=self.auth('manager'),
        )
        self.assertEqual(response.status_code, 200)

    def test_admin_can_create_user(self):
        response = self.api.post(
            '/api/users',
            json={
                'username': 'new_employee',
                'password': PASSWORD,
                'full_name': 'کارمند جدید',
                'role': 'employee',
                'department_id': self.department.pk,
            },
            headers=self.auth('admin'),
        )
        self.assertEqual(response.status_code, 201, response.text)
        self.assertTrue(User.objects.filter(username='new_employee').exists())

    def test_duplicate_username_is_rejected(self):
        response = self.api.post(
            '/api/users',
            json={'username': 'API_EMPLOYEE', 'password': PASSWORD},
            headers=self.auth('admin'),
        )
        self.assertEqual(response.status_code, 409)

    def test_invalid_role_is_rejected(self):
        response = self.api.post(
            '/api/users',
            json={'username': 'bad_role', 'password': PASSWORD, 'role': 'boss'},
            headers=self.auth('admin'),
        )
        self.assertEqual(response.status_code, 422)

    def test_employee_cannot_create_user(self):
        response = self.api.post(
            '/api/users',
            json={'username': 'hacker', 'password': PASSWORD},
            headers=self.auth('employee'),
        )
        self.assertEqual(response.status_code, 403)

    def test_unknown_department_is_rejected(self):
        response = self.api.post(
            '/api/users',
            json={
                'username': 'lost_user',
                'password': PASSWORD,
                'department_id': 9999,
            },
            headers=self.auth('admin'),
        )
        self.assertEqual(response.status_code, 404)

    def test_admin_can_update_user(self):
        response = self.api.patch(
            f'/api/users/{self.employee.pk}',
            json={'full_name': 'کارمند به‌روزشده', 'phone': '09120000000'},
            headers=self.auth('admin'),
        )
        self.assertEqual(response.status_code, 200)
        self.employee.refresh_from_db()
        self.assertEqual(self.employee.full_name, 'کارمند به‌روزشده')

    def test_admin_cannot_deactivate_self(self):
        response = self.api.patch(
            f'/api/users/{self.admin.pk}',
            json={'is_active': False},
            headers=self.auth('admin'),
        )
        self.assertEqual(response.status_code, 400)

    def test_delete_is_soft_and_keeps_tasks(self):
        response = self.api.delete(
            f'/api/users/{self.employee.pk}',
            headers=self.auth('admin'),
        )
        self.assertEqual(response.status_code, 200)

        self.employee.refresh_from_db()
        self.assertFalse(self.employee.is_active)

        self.task.refresh_from_db()
        self.assertEqual(self.task.assignee_id, self.employee.pk)

    def test_employee_cannot_delete_user(self):
        response = self.api.delete(
            f'/api/users/{self.outsider.pk}',
            headers=self.auth('employee'),
        )
        self.assertEqual(response.status_code, 403)

    def test_last_active_admin_cannot_be_demoted(self):
        # مدیر فعلی را مستقیم غیرفعال می‌کنیم تا فقط یک مدیر فعال بماند.
        self.admin.is_active = False
        self.admin.save(update_fields=['is_active'])

        second_admin = User.objects.create_user(
            'api_admin2',
            password=PASSWORD,
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=True,
        )
        token = self.login('api_admin2')

        response = self.api.patch(
            f'/api/users/{second_admin.pk}',
            json={'role': 'employee'},
            headers={'Authorization': f'Bearer {token}'},
        )
        self.assertEqual(response.status_code, 400)
