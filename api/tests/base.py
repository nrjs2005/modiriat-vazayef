"""پایه‌ی تست‌های API: داده‌های نمونه و توکن هر چهار نقش."""

from django.test import TransactionTestCase, override_settings
from fastapi.testclient import TestClient

from api.main import app
from apps.accounts.models import User
from apps.departments.models import Department
from apps.tasks.models import Task

PASSWORD = 'Zx9!pass123'


@override_settings(
    PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'],
)
class ApiTestCase(TransactionTestCase):
    reset_sequences = True

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.api = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        cls.api.close()
        super().tearDownClass()

    def setUp(self):
        self.department = Department.objects.create(name='فناوری اطلاعات')
        self.other_department = Department.objects.create(name='منابع انسانی')

        self.admin = User.objects.create_user(
            'api_admin',
            password=PASSWORD,
            full_name='مدیر سامانه',
            role=User.Role.ADMIN,
            department=self.department,
            is_staff=True,
            is_superuser=True,
        )
        self.hr = User.objects.create_user(
            'api_hr',
            password=PASSWORD,
            full_name='کارشناس منابع انسانی',
            role=User.Role.HR,
            department=self.other_department,
        )
        self.manager = User.objects.create_user(
            'api_manager',
            password=PASSWORD,
            full_name='مدیر واحد',
            role=User.Role.MANAGER,
            department=self.department,
        )
        self.employee = User.objects.create_user(
            'api_employee',
            password=PASSWORD,
            full_name='کارمند',
            role=User.Role.EMPLOYEE,
            department=self.department,
        )
        self.outsider = User.objects.create_user(
            'api_outsider',
            password=PASSWORD,
            full_name='کارمند واحد دیگر',
            role=User.Role.EMPLOYEE,
            department=self.other_department,
        )

        self.task = Task.objects.create(
            title='وظیفه آزمایشی',
            created_by=self.manager,
            assignee=self.employee,
            department=self.department,
        )
        self.other_task = Task.objects.create(
            title='وظیفه دیگر',
            created_by=self.manager,
            assignee=self.outsider,
            department=self.other_department,
        )

        self.tokens = {
            'admin': self.login('api_admin'),
            'hr': self.login('api_hr'),
            'manager': self.login('api_manager'),
            'employee': self.login('api_employee'),
            'outsider': self.login('api_outsider'),
        }

    def login(self, username, password=PASSWORD):
        response = self.api.post(
            '/api/auth/login',
            data={'username': username, 'password': password},
        )
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()['access_token']

    def auth(self, role):
        return {'Authorization': f'Bearer {self.tokens[role]}'}
