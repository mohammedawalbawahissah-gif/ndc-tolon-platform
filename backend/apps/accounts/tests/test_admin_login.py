import pyotp
from django.core.exceptions import ValidationError
from django.test import RequestFactory, TestCase, override_settings

from apps.accounts import throttle, two_factor
from apps.accounts.admin_site import AdminLoginForm
from apps.accounts.models import User

PASSWORD = "a-long-test-password-1"


@override_settings(REQUIRE_TWO_FACTOR=True)
class AdminLoginTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser(
            username="boss", email="boss@example.org", password=PASSWORD
        )

    def enrol(self):
        secret = two_factor.start(self.user)["secret"]
        self.recovery = two_factor.confirm(self.user, pyotp.TOTP(secret).now())

    def form(self, code="", password=PASSWORD):
        data = {"username": "boss@example.org", "password": password, "code": code}
        return AdminLoginForm(RequestFactory().post("/django-admin/login/"), data=data)

    def test_needs_two_step_to_be_set_up(self):
        self.assertFalse(self.form().is_valid())

    def test_needs_the_code(self):
        self.enrol()
        self.assertFalse(self.form().is_valid())
        self.assertFalse(self.form("000000").is_valid())
        self.assertTrue(self.form(self.recovery[0]).is_valid())

    def test_ordinary_staff_are_refused(self):
        self.enrol()
        User.objects.filter(pk=self.user.pk).update(is_superuser=False)
        self.assertFalse(self.form(self.recovery[0]).is_valid())

    def test_locks_after_repeated_failures(self):
        self.enrol()
        for _ in range(throttle.MAX_FAILURES):
            self.form(password="wrong").is_valid()
        form = self.form(self.recovery[0])
        self.assertFalse(form.is_valid())
        self.assertIn("Too many attempts", str(form.non_field_errors()))
        self.assertIsInstance(form.errors.as_data()["__all__"][0], ValidationError)
