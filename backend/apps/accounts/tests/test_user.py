import uuid

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

User = get_user_model()


class UserModelTests(TestCase):
    def test_project_uses_custom_user_with_uuid_key(self):
        user = User.objects.create_user(username="officer", password="a-long-test-password")
        self.assertEqual(User._meta.label, "accounts.User")
        self.assertIsInstance(user.pk, uuid.UUID)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_usernames_are_unique_regardless_of_case(self):
        User.objects.create_user(username="officer")
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user(username="Officer")
