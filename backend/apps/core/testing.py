"""Synthetic fixtures for tests. All names are obviously fake."""

from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from apps.access.models import Role, RoleGrant
from apps.accounts.models import User
from apps.organization.models import Branch, Constituency, ElectoralArea

PASSWORD = "Test-only-passphrase-9"


class ApiTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("sync_roles", stdout=StringIO())
        cls.constituency = Constituency.objects.create(name="Test Constituency", slug="test")
        cls.area_a = ElectoralArea.objects.create(constituency=cls.constituency, name="Test Area A", slug="a")
        cls.area_b = ElectoralArea.objects.create(constituency=cls.constituency, name="Test Area B", slug="b")
        cls.branch_a1 = Branch.objects.create(electoral_area=cls.area_a, name="Test Branch A1", slug="a1")
        cls.branch_a2 = Branch.objects.create(electoral_area=cls.area_a, name="Test Branch A2", slug="a2")
        cls.branch_b1 = Branch.objects.create(electoral_area=cls.area_b, name="Test Branch B1", slug="b1")

    @staticmethod
    def officer(name, role=None, *, area=None, branch=None, **extra):
        user = User.objects.create_user(
            email=f"{name}@example.test", password=PASSWORD, first_name=name, last_name="Test", **extra
        )
        if role:
            ApiTestCase.grant(user, role, area=area, branch=branch)
        return user

    @staticmethod
    def grant(user, code, *, area=None, branch=None, status=RoleGrant.Status.ACTIVE, **extra):
        role = Role.objects.get(code=code)
        return RoleGrant.objects.create(
            user=user,
            role=role,
            level=role.level,
            electoral_area=area,
            branch=branch,
            status=status,
            **extra,
        )

    def login_as(self, user):
        self.client.force_login(user)

    def post(self, url, data=None):
        return self.client.post(url, data or {}, content_type="application/json")

    def patch(self, url, data):
        return self.client.patch(url, data, content_type="application/json")
