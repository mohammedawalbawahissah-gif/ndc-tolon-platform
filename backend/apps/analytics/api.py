from django.db.models import F
from django.http import Http404, HttpResponse
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.services import has_constituency_permission
from apps.audit.services import record
from apps.core.models import Language
from apps.core.public_base import PublicView

from . import exports, services
from .models import PageView

SECTIONS = ["home", "about", "leadership", "news", "article", "events", "event", "structure", "media",
            "contact", "privacy"]  # fmt: skip


class SectionSerializer(serializers.Serializer):
    key = serializers.CharField()
    title = serializers.CharField()
    columns = serializers.ListField(child=serializers.CharField())
    rows = serializers.ListField(child=serializers.ListField(child=serializers.CharField()))
    note = serializers.CharField(allow_blank=True)


def _sections(request):
    if not has_constituency_permission(request.user, "analytics.view_pageview"):
        raise PermissionDenied()
    return services.summary(request.user)


class SummaryView(APIView):
    @extend_schema(responses=SectionSerializer(many=True))
    def get(self, request):
        return Response(_sections(request))


class AnalyticsExportView(APIView):
    TYPES = {
        "excel": (
            exports.xlsx, "xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ),
        "pdf": (exports.pdf, "pdf", "application/pdf"),
    }  # fmt: skip

    @extend_schema(responses={(200, "application/octet-stream"): bytes})
    def get(self, request, kind):
        if kind not in self.TYPES:
            raise Http404
        build, extension, content_type = self.TYPES[kind]
        response = HttpResponse(build(_sections(request)), content_type=content_type)
        response["Content-Disposition"] = f'attachment; filename="summary-{timezone.localdate()}.{extension}"'
        response["Cache-Control"] = "no-store"
        record("analytics.exported", actor=request.user, request=request, format=extension)
        return response


class PageViewSerializer(serializers.Serializer):
    section = serializers.ChoiceField(SECTIONS)
    language = serializers.ChoiceField(Language.values)


class CountView(PublicView):
    """Adds one to today's total. Nothing about the visitor is stored."""

    @extend_schema(request=PageViewSerializer, responses={204: None})
    def post(self, request):
        data = PageViewSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        key = {"day": timezone.localdate(), **data.validated_data}
        PageView.objects.get_or_create(**key)
        PageView.objects.filter(**key).update(views=F("views") + 1)
        return Response(status=204)
