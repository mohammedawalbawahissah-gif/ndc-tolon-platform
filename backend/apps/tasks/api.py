from django.db.models import Q
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.access.services import has_permission_anywhere
from apps.accounts.models import User
from apps.core.resources import ResourceSerializer, ResourceViewSet, Step
from apps.core.units import AREA, BRANCH, one_unit_rule, within
from apps.notifications.services import notify

from .models import Task, TaskNote

VIEW = "tasks.view_task"
CHANGE = "tasks.change_task"
Status = Task.Status


def person(user) -> str:
    return user.get_full_name() or user.email or user.phone or ""


class TaskSerializer(ResourceSerializer):
    unit_name = serializers.CharField(read_only=True)
    status_name = serializers.CharField(source="get_status_display", read_only=True)
    priority_name = serializers.CharField(source="get_priority_display", read_only=True)
    assignee = serializers.PrimaryKeyRelatedField(queryset=User.objects.filter(is_active=True))
    assignee_name = serializers.SerializerMethodField()
    overdue = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = ["id", "title", "description", "assignee", "assignee_name", "due_date", "priority",
                  "priority_name", "electoral_area", "branch", "unit_name", "status", "status_name",
                  "overdue", "actions"]  # fmt: skip
        read_only_fields = ["status"]

    def get_assignee_name(self, obj) -> str:
        return person(obj.assignee)

    def get_overdue(self, obj) -> bool:
        return bool(
            obj.due_date and obj.due_date < timezone.localdate() and obj.status in ("open", "in_progress")
        )

    def validate_assignee(self, user):
        if not has_permission_anywhere(user, VIEW):
            raise serializers.ValidationError("This officer has no role that includes tasks.")
        return user

    def validate(self, attrs):
        one_unit_rule(attrs, self.instance)
        return attrs


class NoteSerializer(serializers.ModelSerializer):
    author_name = serializers.SerializerMethodField()

    class Meta:
        model = TaskNote
        fields = ["note", "author_name", "created_at"]
        extra_kwargs = {"note": {"allow_blank": False}}

    def get_author_name(self, row) -> str:
        return person(row.author)


def _status(value):
    def run(view, task, comment):
        task.status = value
        task.save(update_fields=["status", "updated_at"])
        if value == Status.DONE:
            notify([task.created_by], f"Task completed: {task.title}", f"/portal/tasks/{task.pk}",
                   exclude=view.request.user)  # fmt: skip

    return run


class TaskViewSet(ResourceViewSet):
    model = Task
    serializer_class = TaskSerializer
    area_lookup = AREA
    branch_lookup = BRANCH
    search_in = ("title",)
    filter_on = ("status", "priority")
    # Progress steps need only view permission: may() limits them to the assignee or a manager.
    steps = {
        "start": Step("Start", VIEW, _status(Status.IN_PROGRESS), when=lambda u, t: t.status == Status.OPEN),
        "complete": Step(
            "Mark as done", VIEW, _status(Status.DONE),
            when=lambda u, t: t.status in (Status.OPEN, Status.IN_PROGRESS),
        ),
        "reopen": Step(
            "Reopen", CHANGE, _status(Status.OPEN),
            when=lambda u, t: t.status in (Status.DONE, Status.CANCELLED),
        ),
        "cancel": Step(
            "Cancel task", CHANGE, _status(Status.CANCELLED),
            when=lambda u, t: t.status in (Status.OPEN, Status.IN_PROGRESS),
        ),
    }  # fmt: skip

    @property
    def extra_permissions(self):
        return {"notes": VIEW, "add_note": VIEW}

    def records(self):
        user = self.request.user
        queryset = Task.objects.select_related("assignee", "branch", "electoral_area")
        perm = self.required_permissions.get(self.action, VIEW)
        # Assignees may always read their own task, but not edit it.
        mine = Q(assignee=user) if perm == VIEW else None
        return within(user, perm, queryset, also=mine)

    def available_steps(self, task):
        user = self.request.user
        steps = super().available_steps(task)
        if task.assignee_id == user.pk or self.may(CHANGE, task):
            return steps
        return []

    def may(self, perm, task):
        if task.assignee_id == self.request.user.pk and perm == VIEW:
            return True
        # Moving a task along is for its assignee or someone who manages it.
        wanted = CHANGE if self.action == "act" and perm == VIEW else perm
        return super().may(wanted, task)

    def after_create(self, task):
        notify([task.assignee], f"New task: {task.title}", f"/portal/tasks/{task.pk}",
               exclude=self.request.user)  # fmt: skip

    def perform_update(self, serializer):
        before = serializer.instance.assignee_id
        super().perform_update(serializer)
        if serializer.instance.assignee_id != before:
            self.after_create(serializer.instance)

    @extend_schema(responses=NoteSerializer(many=True))
    @action(detail=True)
    def notes(self, request, pk=None):
        rows = self.get_object().notes.select_related("author")
        return Response(NoteSerializer(rows, many=True).data)

    @extend_schema(request=NoteSerializer, responses={201: NoteSerializer})
    @notes.mapping.post
    def add_note(self, request, pk=None):
        task = self.get_object()
        if not (task.assignee_id == request.user.pk or super().may(CHANGE, task)):
            self.permission_denied(request, message="Only the assignee or a manager can add notes.")
        data = NoteSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        note = TaskNote.objects.create(task=task, author=request.user, **data.validated_data)
        notify([task.created_by, task.assignee], f"Note added to a task: {task.title}",
               f"/portal/tasks/{task.pk}", exclude=request.user)  # fmt: skip
        return Response(NoteSerializer(note).data, status=201)
