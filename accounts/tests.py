from django.test import TestCase
from django.urls import reverse

from .models import User


class AuthenticationSecurityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            "security-resident",
            password="StrongPass123!",
            role=User.Role.RESIDENT,
        )

    def test_login_rejects_invalid_password(self):
        response = self.client.post(reverse("login"), {
            "username": "security-resident",
            "password": "wrong-password",
        })
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_and_logout_with_session(self):
        response = self.client.post(reverse("login"), {
            "username": "security-resident",
            "password": "StrongPass123!",
        })
        self.assertEqual(response.status_code, 302)
        self.assertIn("_auth_user_id", self.client.session)

        response = self.client.post(reverse("logout"))
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_profile_requires_login_and_updates_fields(self):
        response = self.client.get(reverse("profile"))
        self.assertEqual(response.status_code, 302)

        self.client.force_login(self.user)
        response = self.client.post(reverse("profile"), {
            "first_name": "Test",
            "last_name": "Resident",
            "email": "resident@example.com",
            "phone": "9876543210",
        })
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "resident@example.com")

    def test_password_change_requires_login_and_accepts_valid_change(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("password_change"), {
            "old_password": "StrongPass123!",
            "new_password1": "NewStrongPass456!",
            "new_password2": "NewStrongPass456!",
        })
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewStrongPass456!"))

    def test_logout_requires_post(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("logout"))
        self.assertEqual(response.status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)
