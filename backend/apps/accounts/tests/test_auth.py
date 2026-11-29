from datetime import timedelta

from django.test import Client
from django.utils import timezone

from apps.accounts.models import User
from apps.core.testing import PASSWORD, ApiTestCase

LOGIN = "/api/v1/auth/login/"
ME = "/api/v1/auth/me/"
CHANGE = "/api/v1/auth/password/"
USERS = "/api/v1/accounts/users/"


class LoginTests(ApiTestCase):
    def setUp(self):
        self.user = self.officer("ama", phone="0241234567")

    def login(self, identifier, password=PASSWORD):
        return self.post(LOGIN, {"identifier": identifier, "password": password})

    def test_sign_in_with_email_or_any_phone_format(self):
        for identifier in ("AMA@example.test", "0241234567", "+233 24 123 4567"):
            with self.subTest(identifier):
                self.client.logout()
                self.assertEqual(self.login(identifier).status_code, 200)
                self.assertEqual(self.client.get(ME).json()["phone"], "+233241234567")

    def test_every_failure_looks_the_same(self):
        responses = [self.login("ama@example.test", "wrong"), self.login("ghost@example.test")]
        self.user.is_active = False
        self.user.save()
        responses.append(self.login("ama@example.test"))
        self.assertEqual(
            {(r.status_code, r.json()["code"]) for r in responses}, {(400, "invalid_credentials")}
        )

    def test_username_cannot_be_used_to_sign_in(self):
        self.assertEqual(self.login(self.user.username).status_code, 400)

    def test_five_failures_lock_the_identifier_across_formats(self):
        for _ in range(5):
            self.login("0241234567", "wrong")
        self.assertEqual(self.login("+233241234567").status_code, 429)

    def test_login_requires_a_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        data = {"identifier": "ama@example.test", "password": PASSWORD}
        self.assertEqual(client.post(LOGIN, data, content_type="application/json").status_code, 403)
        client.get("/api/v1/auth/csrf/")
        token = client.cookies["csrftoken"].value
        response = client.post(LOGIN, data, content_type="application/json", headers={"X-CSRFToken": token})
        self.assertEqual(response.status_code, 200)

    def test_signed_in_writes_require_a_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post("/api/v1/auth/logout/").status_code, 403)

    def test_session_cookie_is_http_only(self):
        response = self.login("ama@example.test")
        self.assertTrue(response.cookies["sessionid"]["httponly"])


class TemporaryPasswordTests(ApiTestCase):
    def setUp(self):
        self.admin = self.officer("it", "it_admin")

    def create(self, **data):
        self.login_as(self.admin)
        return self.post(USERS, {"first_name": "Kofi", "last_name": "Test", **data})

    def test_new_officer_must_change_password_before_anything_else(self):
        response = self.create(phone="0551234567")
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response["Cache-Control"], "no-store")
        temporary = response.json()["temporary_password"]
        user = User.objects.get(phone="+233551234567")
        self.grant(user, "it_admin")

        client = Client()
        data = {"identifier": "0551234567", "password": temporary}
        self.assertEqual(client.post(LOGIN, data, content_type="application/json").status_code, 200)
        self.assertEqual(client.get(USERS).status_code, 403)
        self.assertEqual(client.get("/api/v1/organization/branches/").status_code, 403)

        change = {"current_password": temporary, "new_password": "A-new-long-passphrase-7"}
        self.assertEqual(client.post(CHANGE, change, content_type="application/json").status_code, 204)
        self.assertEqual(client.get(USERS).status_code, 200)

    def test_temporary_password_expires(self):
        temporary = self.create(email="k@example.test").json()["temporary_password"]
        User.objects.filter(email="k@example.test").update(
            temporary_password_expires_at=timezone.now() - timedelta(minutes=1)
        )
        self.client.logout()
        response = self.post(LOGIN, {"identifier": "k@example.test", "password": temporary})
        self.assertEqual(response.status_code, 400)

    def test_account_needs_an_identifier_and_it_must_be_unused(self):
        self.assertEqual(self.create().status_code, 400)
        self.assertEqual(self.create(email="IT@example.test").status_code, 400)
        self.assertEqual(self.create(phone="123").status_code, 400)

    def test_reset_ends_existing_sessions(self):
        user = self.officer("ama")
        theirs = Client()
        theirs.force_login(user)
        self.login_as(self.admin)
        self.assertEqual(self.post(f"{USERS}{user.pk}/reset-password/").status_code, 200)
        self.assertEqual(theirs.get(ME).status_code, 403)

    def test_admin_cannot_take_over_protected_accounts(self):
        secretary = self.officer("sec", "constituency_secretary")
        pending = self.officer("pending")
        self.grant(pending, "membership_admin", status="pending")
        superuser = self.officer("root", is_superuser=True)
        self.login_as(self.admin)
        for target in (secretary, pending, superuser, self.admin):
            with self.subTest(target.first_name):
                url = f"{USERS}{target.pk}/"
                self.assertEqual(self.post(f"{url}reset-password/").status_code, 403)
                self.assertEqual(self.post(f"{url}deactivate/").status_code, 403)
                self.assertEqual(self.patch(url, {"email": "taken@example.test"}).status_code, 403)

    def test_officer_cannot_remove_both_identifiers(self):
        user = self.officer("ama")
        self.login_as(self.admin)
        self.assertEqual(self.patch(f"{USERS}{user.pk}/", {"email": ""}).status_code, 400)

    def test_ordinary_officer_cannot_manage_accounts(self):
        self.login_as(self.officer("ed", "website_editor"))
        self.assertEqual(self.client.get(USERS).status_code, 403)

    def test_weak_new_password_is_refused(self):
        self.login_as(self.officer("ama"))
        response = self.post(CHANGE, {"current_password": PASSWORD, "new_password": "short"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("new_password", response.json()["fields"])
