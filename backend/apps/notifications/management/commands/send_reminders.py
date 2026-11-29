"""Create in-app reminders. Run once a day; repeating it sends nothing twice."""

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.access.models import RoleGrant
from apps.access.services import _in_force, officers_with
from apps.accounts.models import User
from apps.meetings.models import Meeting
from apps.notifications.services import notify
from apps.organization.models import Branch
from apps.reports.models import ActivityReport
from apps.tasks.models import Task


class Command(BaseCommand):
    help = "Send due reminders for monthly reports, tasks and meetings."

    def handle(self, *args, **options):
        today = timezone.localdate()
        sent = self.reports(today) + self.tasks(today) + self.meetings(today)
        self.stdout.write(f"{sent} reminders created.")

    def reports(self, today) -> int:
        period = (today.replace(day=1) - timedelta(days=1)).replace(day=1)
        done = ActivityReport.objects.filter(
            period=period, branch__isnull=False, submitted_at__isnull=False
        ).values("branch_id")
        sent = 0
        for branch in Branch.objects.filter(is_active=True).exclude(pk__in=done):
            holders = RoleGrant.objects.filter(
                _in_force(), branch=branch, role__permissions__codename="add_activityreport"
            ).values("user_id")
            sent += notify(
                User.objects.filter(pk__in=holders),
                f"Monthly report for {period:%B %Y} is due: {branch.name}",
                "/portal/reports",
                key=f"report:{branch.pk}:{period:%Y-%m}",
            )
        return sent

    def tasks(self, today) -> int:
        sent = 0
        due = Task.objects.filter(
            status__in=["open", "in_progress"], due_date__lte=today + timedelta(days=2)
        ).select_related("assignee")
        for task in due:
            word = "overdue" if task.due_date < today else "due soon"
            sent += notify(
                [task.assignee],
                f"Task {word}: {task.title}",
                f"/portal/tasks/{task.pk}",
                key=f"task:{task.pk}:{word}:{task.due_date}",
            )
        return sent

    def meetings(self, today) -> int:
        sent = 0
        tomorrow = Meeting.objects.filter(status="scheduled", starts_at__date=today + timedelta(days=1))
        for meeting in tomorrow.select_related("branch", "electoral_area"):
            sent += notify(
                officers_with("meetings.view_meeting", area=meeting.electoral_area, branch=meeting.branch),
                f"Meeting tomorrow: {meeting.title}",
                f"/portal/meetings/{meeting.pk}",
                key=f"meeting:{meeting.pk}:{meeting.starts_at.date()}",
            )
        return sent
