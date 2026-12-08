from django.test import TestCase
from django.urls import reverse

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
        self.assertRedirects(response, reverse('tasks:task_list'))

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
        self.assertRedirects(response, reverse('tasks:task_list'))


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
        self.assertRedirects(response, reverse('tasks:task_list'))

    def test_successful_login_redirects_to_tasks(self):
        response = self.client.post(reverse('accounts:login'), {
            'username': 'loginuser',
            'password': 'Zx9!pass123',
        })
        self.assertRedirects(response, reverse('tasks:task_list'), fetch_redirect_response=False)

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
