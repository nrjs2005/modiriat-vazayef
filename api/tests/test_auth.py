"""تست‌های احراز هویت API."""

from datetime import timedelta

from django.utils import timezone

from api.tests.base import PASSWORD, ApiTestCase


class AuthApiTests(ApiTestCase):
    def test_login_returns_jwt_and_user(self):
        response = self.api.post(
            '/api/auth/login',
            data={'username': 'api_manager', 'password': PASSWORD},
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body['token_type'], 'bearer')
        self.assertTrue(body['access_token'])
        self.assertEqual(body['user']['username'], 'api_manager')
        self.assertEqual(body['user']['role'], 'manager')

    def test_username_is_case_insensitive(self):
        response = self.api.post(
            '/api/auth/login',
            data={'username': 'API_MANAGER', 'password': PASSWORD},
        )
        self.assertEqual(response.status_code, 200)

    def test_me_returns_current_user(self):
        response = self.api.get('/api/auth/me', headers=self.auth('employee'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['username'], 'api_employee')

    def test_me_requires_token(self):
        self.assertEqual(self.api.get('/api/auth/me').status_code, 401)

    def test_me_rejects_invalid_token(self):
        response = self.api.get(
            '/api/auth/me',
            headers={'Authorization': 'Bearer not-a-real-token'},
        )
        self.assertEqual(response.status_code, 401)

    def test_wrong_password_counts_failure(self):
        self.api.post(
            '/api/auth/login',
            data={'username': 'api_employee', 'password': 'wrong-pass'},
        )
        self.employee.refresh_from_db()
        self.assertEqual(self.employee.failed_login_attempts, 1)

    def test_account_locks_after_five_failures(self):
        for _ in range(4):
            response = self.api.post(
                '/api/auth/login',
                data={'username': 'api_employee', 'password': 'wrong-pass'},
            )
            self.assertEqual(response.status_code, 401)

        response = self.api.post(
            '/api/auth/login',
            data={'username': 'api_employee', 'password': 'wrong-pass'},
        )
        self.assertEqual(response.status_code, 423)

        self.employee.refresh_from_db()
        self.assertIsNotNone(self.employee.locked_until)
        self.assertGreater(self.employee.locked_until, timezone.now())

        # حتی رمز صحیح هم در مدت قفل پذیرفته نمی‌شود.
        response = self.api.post(
            '/api/auth/login',
            data={'username': 'api_employee', 'password': PASSWORD},
        )
        self.assertEqual(response.status_code, 423)

    def test_locked_account_returns_423(self):
        self.employee.locked_until = timezone.now() + timedelta(minutes=5)
        self.employee.save(update_fields=['locked_until'])

        response = self.api.post(
            '/api/auth/login',
            data={'username': 'api_employee', 'password': PASSWORD},
        )
        self.assertEqual(response.status_code, 423)
        self.assertIn('قفل', response.json()['detail'])

    def test_successful_login_resets_counter(self):
        self.employee.failed_login_attempts = 3
        self.employee.save(update_fields=['failed_login_attempts'])

        self.login('api_employee')

        self.employee.refresh_from_db()
        self.assertEqual(self.employee.failed_login_attempts, 0)

    def test_inactive_user_cannot_login(self):
        self.employee.is_active = False
        self.employee.save(update_fields=['is_active'])

        response = self.api.post(
            '/api/auth/login',
            data={'username': 'api_employee', 'password': PASSWORD},
        )
        self.assertEqual(response.status_code, 403)

    def test_change_password(self):
        response = self.api.post(
            '/api/auth/change-password',
            json={'old_password': PASSWORD, 'new_password': 'NewZx9!pass456'},
            headers=self.auth('employee'),
        )
        self.assertEqual(response.status_code, 200)

        self.login('api_employee', password='NewZx9!pass456')

    def test_change_password_requires_correct_old_password(self):
        response = self.api.post(
            '/api/auth/change-password',
            json={'old_password': 'wrong-pass', 'new_password': 'NewZx9!pass456'},
            headers=self.auth('employee'),
        )
        self.assertEqual(response.status_code, 400)

    def test_change_password_rejects_weak_password(self):
        response = self.api.post(
            '/api/auth/change-password',
            json={'old_password': PASSWORD, 'new_password': '12345678'},
            headers=self.auth('employee'),
        )
        self.assertEqual(response.status_code, 400)
