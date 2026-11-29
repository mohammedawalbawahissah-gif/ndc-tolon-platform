import uuid

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase

from apps.accounts.identifiers import normalize_phone
from apps.accounts.models import User


class PhoneTests(SimpleTestCase):
    def test_ghana_numbers_have_one_stored_form(self):
        for value in ("0241234567", "024 123 4567", "+233241234567", "233241234567", "(024) 123-4567"):
            self.assertEqual(normalize_phone(value), "+233241234567", value)

    def test_bad_numbers_are_rejected(self):
        for value in ("12345", "+23324123", "02412345678", "phone"):
            with self.assertRaises(ValidationError, msg=value):
                normalize_phone(value)


class UserModelTests(TestCase):
    def test_uuid_key_and_internal_username(self):
        user = User.objects.create_user(email="Officer@Example.test")
        self.assertIsInstance(user.pk, uuid.UUID)
        self.assertEqual(len(user.username), 32)
        self.assertEqual(user.email, "officer@example.test")
        self.assertIsNone(user.phone)

    def test_an_officer_needs_an_email_or_a_phone(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user()

    def test_email_and_phone_are_unique(self):
        User.objects.create_user(email="a@example.test", phone="0241234567")
        for extra in ({"email": "A@example.test"}, {"phone": "+233241234567"}):
            with self.assertRaises(IntegrityError), transaction.atomic():
                User.objects.create_user(**extra)
