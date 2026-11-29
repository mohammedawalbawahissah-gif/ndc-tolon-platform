from unittest import mock

from django.db.utils import OperationalError
from django.test import TestCase
from django.urls import reverse


class HealthTests(TestCase):
    def test_anonymous_visitor_gets_ok(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_database_failure_returns_503_without_details(self):
        with mock.patch("apps.core.views.connection.cursor", side_effect=OperationalError("secret host")):
            response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "unavailable"})

    def test_developer_tools_are_not_exposed_outside_debug(self):
        for url in ("/django-admin/", "/api/schema/", "/api/docs/"):
            self.assertEqual(self.client.get(url).status_code, 404, url)
