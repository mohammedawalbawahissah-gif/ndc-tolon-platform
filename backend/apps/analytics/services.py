"""Totals only. Each section appears only for officers who may see its source."""

from datetime import timedelta

from django.db.models import Count, Sum
from django.utils import timezone

from apps.access.services import has_constituency_permission
from apps.contact.models import Enquiry
from apps.events.models import Event, EventRegistration
from apps.membership.models import Member
from apps.reports.models import ActivityReport
from apps.tasks.models import Task

from .models import PageView

SMALL = 10


def may_see_membership(user) -> bool:
    return any(
        has_constituency_permission(user, p)
        for p in ("membership.view_member", "membership.view_membership_totals")
    )


def suppress(rows: list[tuple[str, int]]) -> list[list]:
    """Hide counts from 1 to 9. If only one would be hidden, hide the next smallest
    too, so that it cannot be worked out from the total."""
    hidden = {i for i, (_, n) in enumerate(rows) if 0 < n < SMALL}
    if len(hidden) == 1:
        others = [(n, i) for i, (_, n) in enumerate(rows) if i not in hidden and n > 0]
        if others:
            hidden.add(min(others)[1])
    return [[label, f"fewer than {SMALL}" if 0 < n < SMALL else ("not shown" if i in hidden else n)]
            for i, (label, n) in enumerate(rows)]  # fmt: skip


def _counts(queryset, field: str, labels) -> list[tuple[str, int]]:
    found = dict(queryset.values_list(field).annotate(Count("pk")).order_by())
    return [(label, found.get(value, 0)) for value, label in labels]


def table(key, title, columns, rows, note=""):
    return {"key": key, "title": title, "columns": columns, "rows": [list(r) for r in rows], "note": note}


def summary(user) -> list[dict]:
    sections = []
    since = timezone.localdate() - timedelta(days=30)
    can = lambda perm: has_constituency_permission(user, perm)  # noqa: E731

    if may_see_membership(user):
        current = Member.objects.filter(removed_at__isnull=True)
        total = current.count()
        by_branch = list(current.values_list("branch__name").annotate(n=Count("pk")).order_by("branch__name"))
        note = "Counts below 10 are not shown, to protect individuals."
        sections.append(
            table(
                "members_total",
                "Membership records",
                ["Measure", "Number"],
                suppress([("All records", total)]),
                note,
            )  # fmt: skip
        )
        for key, title, field, choices in (
            ("members_verification", "By verification", "verification", Member.Verification.choices),
            ("members_activity", "By status", "activity", Member.Activity.choices),
        ):
            sections.append(
                table(key, title, ["Group", "Members"], suppress(_counts(current, field, choices)), note)
            )
        sections.append(
            table("members_branch", "By Branch", ["Branch", "Members"], suppress(by_branch), note)
        )
    if can("reports.view_activityreport"):
        sections.append(
            table(
                "reports",
                "Monthly reports",
                ["Status", "Reports"],
                _counts(ActivityReport.objects.all(), "status", ActivityReport.Status.choices),
            )
        )
    if can("tasks.view_task"):
        rows = _counts(Task.objects.all(), "status", Task.Status.choices)
        overdue = Task.objects.filter(
            status__in=["open", "in_progress"], due_date__lt=timezone.localdate()
        ).count()
        sections.append(table("tasks", "Tasks", ["Status", "Tasks"], [*rows, ("Overdue", overdue)]))
    if can("events.view_event"):
        rows = _counts(Event.objects.all(), "status", Event.Status.choices)
        if can("events.view_eventregistration"):
            rows.append(("Registrations received", EventRegistration.objects.count()))
        sections.append(table("events", "Events", ["Measure", "Number"], rows))
    if can("contact.view_enquiry"):
        sections.append(
            table(
                "enquiries",
                "Website messages",
                ["Status", "Messages"],
                _counts(Enquiry.objects.all(), "status", Enquiry.Status.choices),
            )  # fmt: skip
        )
    views = (
        PageView.objects.filter(day__gte=since).values_list("section").annotate(n=Sum("views")).order_by("-n")
    )
    sections.append(
        table(
            "website",
            "Website page views, last 30 days",
            ["Section", "Views"],
            views,
            "Page loads, not people. No visitor information is kept.",
        )  # fmt: skip
    )
    return sections
