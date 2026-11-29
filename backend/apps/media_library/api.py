from django.db import transaction
from django.urls import reverse
from rest_framework import serializers
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser

from apps.core.files import clean_image, serve
from apps.core.resources import ResourceSerializer, ResourceViewSet, Step

from .models import Album, MediaAsset


def public_file_url(asset) -> str | None:
    """Address of a photo that may be shown publicly, else None."""
    if asset and asset.is_public and asset.kind == MediaAsset.Kind.IMAGE:
        return reverse("public-file", args=[asset.pk])
    return None


class AlbumSerializer(ResourceSerializer):
    class Meta:
        model = Album
        fields = ["id", "title", "title_dag", "description", "is_public", "created_at", "actions"]
        read_only_fields = ["is_public"]


class MediaAssetSerializer(ResourceSerializer):
    upload = serializers.FileField(write_only=True, required=False)
    album_title = serializers.CharField(source="album.title", read_only=True, default=None)
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = MediaAsset
        fields = ["id", "kind", "title", "caption", "caption_dag", "album", "album_title", "video_url",
                  "upload", "file_url", "width", "height", "is_public", "created_at", "actions"]  # fmt: skip
        read_only_fields = ["width", "height", "is_public"]

    def get_file_url(self, obj) -> str | None:
        return f"/api/v1/media/assets/{obj.pk}/file/" if obj.file else None

    def validate_video_url(self, value):
        if value and not value.startswith("https://"):
            raise serializers.ValidationError("Use a link that starts with https://")
        return value

    def validate(self, attrs):
        if self.instance is None:
            kind = attrs.get("kind", MediaAsset.Kind.IMAGE)
            if kind == MediaAsset.Kind.IMAGE:
                if not attrs.get("upload"):
                    raise serializers.ValidationError({"upload": "Choose a photo."})
                try:
                    content, width, height = clean_image(attrs.pop("upload"))
                except serializers.ValidationError as exc:
                    raise serializers.ValidationError({"upload": exc.detail}) from exc
                attrs.update(file=content, width=width, height=height, video_url="")
            else:
                attrs.pop("upload", None)
                if not attrs.get("video_url"):
                    raise serializers.ValidationError({"video_url": "Give the video's address."})
        else:
            # The content of a record never changes: add a new one instead.
            for fixed in ("upload", "kind", "video_url"):
                attrs.pop(fixed, None)
        return attrs


def _set_public(value):
    def run(view, obj, comment):
        obj.is_public = value
        obj.save(update_fields=["is_public", "updated_at"])

    return run


PUBLISH = "media_library.publish_mediaasset"
PUBLISH_STEPS = {
    "publish": Step("Show on website", PUBLISH, _set_public(True), when=lambda u, o: not o.is_public),
    "unpublish": Step("Hide from website", PUBLISH, _set_public(False), when=lambda u, o: o.is_public),
}


class AlbumViewSet(ResourceViewSet):
    model = Album
    serializer_class = AlbumSerializer
    search_in = ("title",)
    steps = PUBLISH_STEPS


class MediaAssetViewSet(ResourceViewSet):
    model = MediaAsset
    serializer_class = MediaAssetSerializer
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    search_in = ("title", "caption")
    filter_on = ("album", "kind", "is_public")
    steps = PUBLISH_STEPS
    allow_delete = True

    def destroy(self, request, *args, **kwargs):
        asset = self.get_object()
        name, storage = asset.file.name, asset.file.storage
        response = super().destroy(request, *args, **kwargs)  # refused while the photo is in use
        if name:
            transaction.on_commit(lambda: storage.delete(name))
        return response

    @property
    def extra_permissions(self):
        return {"file": "media_library.view_mediaasset"}

    def base_queryset(self):
        return MediaAsset.objects.select_related("album")

    @action(detail=True)
    def file(self, request, pk=None):
        return serve(self.get_object().file)
