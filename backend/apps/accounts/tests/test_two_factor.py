import time

import pyotp
from django.test import override_settings

from apps.accounts import two_factor
from apps.accounts.models import TwoFactor
from apps.core.testing import PASSWORD, ApiTestCase

LOGIN = "/api/v1/auth/login/"


class TwoFactorTests(ApiTestCase):
    def enrol(self, user):
        self.login_as(user)
        setup = self.post("/api/v1/auth/2fa/setup/", {"password": PASSWORD}).json()
        totp = pyotp.TOTP(setup["secret"])
        self.assertIn("<svg", setup["qr_svg"])
        # Use the previous time step, leaving the current one free for sign-in.
        code = totp.at(time.time() - 30)
        response = self.post("/api/v1/auth/2fa/confirm/", {"code": code})
        self.assertEqual(response.status_code, 200, response.content)
        return totp, response.json()["recovery_codes"]

    def sign_in(self, user, **extra):
        self.client.logout()
        return self.post(LOGIN, {"identifier": user.email, "password": PASSWORD, **extra})

    def test_sign_in_needs_the_code_once_set_up(self):
        user = self.officer("two")
        totp, recovery = self.enrol(user)
        stored = TwoFactor.objects.get()
        self.assertNotIn(totp.secret, stored.secret_enc)
        self.assertNotIn(recovery[0], str(stored.recovery_codes))

        self.assertEqual(self.sign_in(user).json()["code"], "two_factor_required")
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertEqual(self.sign_in(user, code="000000x").json()["code"], "invalid_code")
        code = totp.now()
        self.assertEqual(self.sign_in(user, code=code).status_code, 200)
        self.assertEqual(self.sign_in(user, code=code).json()["code"], "invalid_code")  # no reuse
        self.assertEqual(self.sign_in(user, code=recovery[0]).status_code, 200)
        self.assertEqual(self.sign_in(user, code=recovery[0]).json()["code"], "invalid_code")

    def test_wrong_codes_lock_sign_in(self):
        user = self.officer("lock")
        totp, _ = self.enrol(user)
        for _ in range(5):
            self.sign_in(user, code="111111x")
        self.assertEqual(self.sign_in(user, code=totp.now()).status_code, 429)

    @override_settings(REQUIRE_TWO_FACTOR=True)
    def test_sensitive_roles_must_set_it_up_before_working(self):
        secretary = self.officer("sec", "constituency_secretary")
        plain = self.officer("plain", "website_editor")
        self.login_as(plain)
        self.assertEqual(self.client.get("/api/v1/content/publications/").status_code, 200)
        self.login_as(secretary)
        self.assertTrue(self.client.get("/api/v1/auth/me/").json()["must_set_up_two_factor"])
        self.assertEqual(self.client.get("/api/v1/content/publications/").status_code, 403)
        self.enrol(secretary)
        self.assertEqual(self.client.get("/api/v1/content/publications/").status_code, 200)
        response = self.post("/api/v1/auth/2fa/disable/", {"password": PASSWORD, "code": "1"})
        self.assertEqual(response.json()["code"], "required")

    def test_only_the_super_administrator_resets_a_protected_account(self):
        secretary = self.officer("sec2", "constituency_secretary")
        self.enrol(secretary)
        it = self.officer("it", "it_admin")
        self.login_as(it)
        url = f"/api/v1/accounts/users/{secretary.pk}/reset-two-factor/"
        self.assertEqual(self.post(url).status_code, 403)
        root = self.officer("root", is_superuser=True)
        self.login_as(root)
        self.assertEqual(self.post(url).status_code, 204)
        self.assertFalse(two_factor.enabled(secretary))
