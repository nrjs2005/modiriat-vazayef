"""تست‌های API واحدهای سازمانی."""

from apps.departments.models import Department
from api.tests.base import PASSWORD, ApiTestCase


class DepartmentApiTests(ApiTestCase):
    def test_list_requires_authentication(self):
        self.assertEqual(self.api.get('/api/departments').status_code, 401)

    def test_all_roles_can_list_departments(self):
        for role in ('admin', 'hr', 'manager', 'employee'):
            response = self.api.get('/api/departments', headers=self.auth(role))
            self.assertEqual(response.status_code, 200, role)
            self.assertEqual(response.json()['total'], 2)

    def test_detail_includes_counts(self):
        response = self.api.get(
            f'/api/departments/{self.department.pk}',
            headers=self.auth('employee'),
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body['name'], 'فناوری اطلاعات')
        self.assertEqual(body['members_count'], 3)

    def test_employee_cannot_create_department(self):
        response = self.api.post(
            '/api/departments',
            json={'name': 'واحد جدید'},
            headers=self.auth('employee'),
        )
        self.assertEqual(response.status_code, 403)

    def test_admin_can_create_department(self):
        response = self.api.post(
            '/api/departments',
            json={
                'name': 'پشتیبانی',
                'description': 'واحد پشتیبانی',
                'manager_id': self.employee.pk,
            },
            headers=self.auth('admin'),
        )
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()['manager']['username'], 'api_employee')
        self.assertTrue(Department.objects.filter(name='پشتیبانی').exists())

    def test_duplicate_name_is_rejected(self):
        response = self.api.post(
            '/api/departments',
            json={'name': 'فناوری اطلاعات'},
            headers=self.auth('admin'),
        )
        self.assertEqual(response.status_code, 409)

    def test_manager_cannot_update_department(self):
        response = self.api.patch(
            f'/api/departments/{self.department.pk}',
            json={'description': 'تغییر'},
            headers=self.auth('manager'),
        )
        self.assertEqual(response.status_code, 403)

    def test_admin_can_update_department(self):
        response = self.api.patch(
            f'/api/departments/{self.department.pk}',
            json={'description': 'توضیح تازه', 'manager_id': self.manager.pk},
            headers=self.auth('admin'),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['manager']['username'], 'api_manager')

    def test_delete_with_members_is_conflict(self):
        response = self.api.delete(
            f'/api/departments/{self.department.pk}',
            headers=self.auth('admin'),
        )
        self.assertEqual(response.status_code, 409)

    def test_admin_can_delete_empty_department(self):
        empty = Department.objects.create(name='واحد خالی')

        response = self.api.delete(
            f'/api/departments/{empty.pk}',
            headers=self.auth('admin'),
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Department.objects.filter(pk=empty.pk).exists())

    def test_employee_cannot_delete_department(self):
        response = self.api.delete(
            f'/api/departments/{self.other_department.pk}',
            headers=self.auth('employee'),
        )
        self.assertEqual(response.status_code, 403)
