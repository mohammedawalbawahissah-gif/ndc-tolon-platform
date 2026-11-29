import re
from pathlib import PurePosixPath

from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.core.files import check_document, serve
from apps.core.resources import ResourceSerializer, ResourceViewSet
from apps.core.units import AREA, BRANCH, one_unit_rule, within

from .models import Document, DocumentVersion

RESTRICTED = "documents.view_restricted_document"


def safe_name(name: str) -> str:
    stem = PurePosixPath(name.replace("\\", "/")).name
    return re.sub(r"[^\w.\- ()]", "_", stem)[-150:] or "document"


def add_version(document, upload, user) -> DocumentVersion:
    check_document(upload)
    latest = DocumentVersion.objects.filter(document=document).order_by("-number").first()
    return DocumentVersion.objects.create(
        document=document,
        number=latest.number + 1 if latest else 1,
        file=upload,
        original_name=safe_name(upload.name),
        size=upload.size,
        uploaded_by=user,
    )


class DocumentSerializer(ResourceSerializer):
    file = serializers.FileField(write_only=True, required=False)
    unit_name = serializers.CharField(read_only=True)
    category_name = serializers.CharField(source="get_category_display", read_only=True)
    confidentiality_name = serializers.CharField(source="get_confidentiality_display", read_only=True)

    class Meta:
        model = Document
        fields = ["id", "title", "category", "category_name", "confidentiality", "confidentiality_name",
                  "electoral_area", "branch", "unit_name", "file", "created_at", "actions"]  # fmt: skip

    def validate(self, attrs):
        one_unit_rule(attrs, self.instance)
        if self.instance is None:
            if not attrs.get("file"):
                raise serializers.ValidationError({"file": "Choose a file."})
            try:
                check_document(attrs["file"])
            except serializers.ValidationError as exc:
                raise serializers.ValidationError({"file": exc.detail}) from exc
        else:
            attrs.pop("file", None)  # new files arrive as new versions
        return attrs

    def create(self, validated_data):
        upload = validated_data.pop("file")
        document = super().create(validated_data)
        add_version(document, upload, validated_data["created_by"])
        return document


class VersionSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.SerializerMethodField()

    class Meta:
        model = DocumentVersion
        fields = ["number", "original_name", "size", "uploaded_by_name", "created_at"]

    def get_uploaded_by_name(self, row) -> str:
        return row.uploaded_by.get_full_name() or row.uploaded_by.email or row.uploaded_by.phone or ""


class VersionUploadSerializer(serializers.Serializer):
    file = serializers.FileField()


class DocumentViewSet(ResourceViewSet):
    model = Document
    serializer_class = DocumentSerializer
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    area_lookup = AREA
    branch_lookup = BRANCH
    search_in = ("title",)
    filter_on = ("category", "confidentiality", "branch", "electoral_area")

    @property
    def extra_permissions(self):
        return {
            "versions": "documents.view_document",
            "add_new_version": "documents.change_document",
            "download": "documents.view_document",
        }

    def records(self):
        queryset = super().records().select_related("branch", "electoral_area")
        # Restricted files: only holders of the extra permission, and whoever filed them.
        user = self.request.user
        unrestricted = Q(confidentiality=Document.Confidentiality.INTERNAL) | Q(created_by=user)
        return within(user, RESTRICTED, queryset, also=unrestricted)

    @extend_schema(responses=VersionSerializer(many=True))
    @action(detail=True)
    def versions(self, request, pk=None):
        rows = self.get_object().versions.select_related("uploaded_by")
        return Response(VersionSerializer(rows, many=True).data)

    @extend_schema(request=VersionUploadSerializer, responses={201: VersionSerializer})
    @versions.mapping.post
    @transaction.atomic
    def add_new_version(self, request, pk=None):
        document = Document.objects.select_for_update().get(pk=self.get_object().pk)
        data = VersionUploadSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        try:
            version = add_version(document, data.validated_data["file"], request.user)
        except serializers.ValidationError as exc:
            raise serializers.ValidationError({"file": exc.detail}) from exc
        self.audit("version_added", document, number=version.number)
        return Response(VersionSerializer(version).data, status=201)

    @extend_schema(responses={(200, "application/octet-stream"): bytes})
    @action(detail=True, url_path=r"versions/(?P<number>\d+)/download")
    def download(self, request, pk=None, number=None):
        document = self.get_object()
        version = get_object_or_404(document.versions, number=number)
        self.audit("downloaded", document, number=version.number)
        return serve(version.file, download_name=version.original_name)
