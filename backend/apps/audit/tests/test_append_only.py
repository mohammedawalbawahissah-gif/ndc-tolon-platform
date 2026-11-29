from django.db import DatabaseError, connection, transaction
from django.test import TestCase

from apps.audit.models import AuditEvent
from apps.audit.services import record


class AppendOnlyTests(TestCase):
    def test_application_code_cannot_change_or_delete(self):
        event = record("test.event")
        with self.assertRaises(TypeError):
            event.save()
        with self.assertRaises(TypeError):
            event.delete()
        with self.assertRaises(TypeError):
            AuditEvent.objects.all().update(action="x")
        with self.assertRaises(TypeError):
            AuditEvent.objects.all().delete()

    def test_database_blocks_raw_sql_too(self):
        record("test.event")
        for sql in ("UPDATE audit_auditevent SET action = 'x'", "DELETE FROM audit_auditevent"):
            with self.assertRaises(DatabaseError), transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(sql)
        self.assertEqual(AuditEvent.objects.get().action, "test.event")
