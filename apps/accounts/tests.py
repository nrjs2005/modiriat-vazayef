from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import LOGIN_LOCKOUT_MINUTES, MAX_FAILED_LOGIN_ATTEMPTS
from .models import User


class SignupTests(TestCase):
    def setUp(self):
        self.url = reverse('accounts:signup')
        self.data = {
            'username': 'newuser',
            'full_name': 'New User',
            'email': 'new@example.com',
            'phone': '09120000000',
            'password1': 'Zx9!pass123',
            'password2': 'Zx9!pass123',
        }

    def test_signup_page_renders(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'ساخت حساب کاربری')

    def test_signup_creates_employee_and_logs_in(self):
        response = self.client.post(self.url, self.data)
        self.assertRedirects(response, reverse('dashboard'))

        user = User.objects.get(username='newuser')
        self.assertEqual(user.role, User.Role.EMPLOYEE)
        self.assertEqual(user.full_name, 'New User')
        self.assertIn('_auth_user_id', self.client.session)

    def test_role_cannot_be_injected_from_form(self):
        self.client.post(self.url, dict(self.data, role=User.Role.ADMIN))
        user = User.objects.get(username='newuser')
        self.assertEqual(user.role, User.Role.EMPLOYEE)

    def test_password_mismatch_is_rejected(self):
        response = self.client.post(self.url, dict(self.data, password2='Different123!'))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='newuser').exists())

    def test_duplicate_username_is_rejected(self):
        User.objects.create_user('newuser', password='Zx9!pass123')
        response = self.client.post(self.url, self.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.filter(username='newuser').count(), 1)

    def test_authenticated_user_is_redirected(self):
        user = User.objects.create_user('logged_in', password='Zx9!pass123')
        self.client.force_login(user)
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse('dashboard'))


class LoginPageTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            'loginuser', password='Zx9!pass123',
            role=User.Role.EMPLOYEE,
        )

    def test_login_page_renders(self):
        response = self.client.get(reverse('accounts:login'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'ورود به سامانه')

    def test_authenticated_user_visiting_login_is_redirected(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('accounts:login'))
        self.assertRedirects(response, reverse('dashboard'))

    def test_successful_login_redirects_to_dashboard(self):
        response = self.client.post(reverse('accounts:login'), {
            'username': 'loginuser',
            'password': 'Zx9!pass123',
        })
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)

    def test_failed_login_keeps_username(self):
        response = self.client.post(reverse('accounts:login'), {
            'username': 'loginuser',
            'password': 'wrong-password',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'value="loginuser"')
        self.assertContains(response, 'نام کاربری یا رمز عبور درست نیست')

    def test_logout_requires_post(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('accounts:logout'))
        self.assertEqual(response.status_code, 405)

    def test_logout_post_ends_session(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('accounts:logout'))
        self.assertRedirects(
            response, reverse('accounts:login'), fetch_redirect_response=False,
        )
        self.assertNotIn('_auth_user_id', self.client.session)


class LoginLockoutTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('lockme', password='Zx9!pass123')
        self.url = reverse('accounts:login')

    def _fail_login(self, times):
        for _ in range(times):
            self.client.post(self.url, {'username': 'lockme', 'password': 'wrong-pass'})

    def test_failed_attempts_are_counted(self):
        self._fail_login(2)
        self.user.refresh_from_db()
        self.assertEqual(self.user.failed_login_attempts, 2)

    def test_account_locks_after_max_attempts(self):
        self._fail_login(MAX_FAILED_LOGIN_ATTEMPTS)
        self.user.refresh_from_db()
        self.assertIsNotNone(self.user.locked_until)
        self.assertGreater(self.user.locked_until, timezone.now())

    def test_locked_message_is_shown(self):
        self._fail_login(MAX_FAILED_LOGIN_ATTEMPTS)
        response = self.client.post(self.url, {
            'username': 'lockme', 'password': 'Zx9!pass123',
        })
        self.assertContains(response, 'قفل')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_correct_password_rejected_while_locked(self):
        self.user.locked_until = timezone.now() + timedelta(minutes=5)
        self.user.save(update_fields=['locked_until'])
        self.client.post(self.url, {'username': 'lockme', 'password': 'Zx9!pass123'})
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_login_works_after_lock_expires(self):
        self.user.locked_until = timezone.now() - timedelta(minutes=1)
        self.user.failed_login_attempts = 3
        self.user.save(update_fields=['locked_until', 'failed_login_attempts'])
        response = self.client.post(self.url, {
            'username': 'lockme', 'password': 'Zx9!pass123',
        })
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)
        self.user.refresh_from_db()
        self.assertEqual(self.user.failed_login_attempts, 0)
        self.assertIsNone(self.user.locked_until)

    def test_successful_login_resets_counter(self):
        self.user.failed_login_attempts = 2
        self.user.save(update_fields=['failed_login_attempts'])
        self.client.post(self.url, {'username': 'lockme', 'password': 'Zx9!pass123'})
        self.user.refresh_from_db()
        self.assertEqual(self.user.failed_login_attempts, 0)


class PasswordChangeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('changeme', password='Zx9!pass123')
        self.client.force_login(self.user)
        self.url = reverse('accounts:password_change')

    def test_page_renders(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'تغییر رمز عبور')

    def test_anonymous_is_redirected_to_login(self):
        self.client.logout()
        response = self.client.get(self.url)
        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={self.url}",
            fetch_redirect_response=False,
        )

    def test_password_change_works(self):
        response = self.client.post(self.url, {
            'old_password': 'Zx9!pass123',
            'new_password1': 'NewZx9!pass456',
            'new_password2': 'NewZx9!pass456',
        })
        self.assertRedirects(
            response, reverse('accounts:password_change_done'),
            fetch_redirect_response=False,
        )
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('NewZx9!pass456'))

    def test_wrong_old_password_is_rejected(self):
        response = self.client.post(self.url, {
            'old_password': 'wrong-pass',
            'new_password1': 'NewZx9!pass456',
            'new_password2': 'NewZx9!pass456',
        })
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('Zx9!pass123'))


class PasswordResetTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            'forgetme', password='Zx9!pass123', email='forgetme@example.com',
        )

    def test_form_renders(self):
        response = self.client.get(reverse('accounts:password_reset'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'فراموشی رمز عبور')

    def test_submit_redirects_to_done(self):
        response = self.client.post(reverse('accounts:password_reset'), {
            'email': 'forgetme@example.com',
        })
        self.assertRedirects(
            response, reverse('accounts:password_reset_done'),
            fetch_redirect_response=False,
        )

    def test_done_page_renders(self):
        response = self.client.get(reverse('accounts:password_reset_done'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'ایمیل بازیابی ارسال شد')

    def test_invalid_link_shows_error(self):
        response = self.client.get(
            reverse('accounts:password_reset_confirm', args=['invalid', 'bad-token']),
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'لینک نامعتبر')
