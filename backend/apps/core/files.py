"""Upload checks. Files are stored privately and only served through views that check access."""

import io
import mimetypes
import uuid
import zipfile
from pathlib import PurePosixPath

from django.core.files.base import ContentFile
from django.http import FileResponse, Http404
from django.utils import timezone
from PIL import Image, ImageOps, UnidentifiedImageError
from rest_framework import serializers

MAX_IMAGE_BYTES = 8 * 1024 * 1024
MAX_IMAGE_PIXELS = 40_000_000
MAX_DOCUMENT_BYTES = 10 * 1024 * 1024
IMAGE_FORMATS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}


def stored_name(folder: str, extension: str) -> str:
    """Never keep the uploaded file name in the storage path."""
    return f"{folder}/{timezone.now():%Y/%m}/{uuid.uuid4().hex}.{extension}"


def upload_path(instance, filename: str) -> str:
    extension = PurePosixPath(filename).suffix.lstrip(".").lower() or "bin"
    return stored_name(instance._meta.app_label, extension)


def clean_image(upload) -> tuple[ContentFile, int, int]:
    """Re-encode an image so that location and camera data are removed."""
    if upload.size > MAX_IMAGE_BYTES:
        raise serializers.ValidationError("Choose an image of 8 MB or less.")
    try:
        image = Image.open(upload)
        kind = image.format
        if kind not in IMAGE_FORMATS:
            raise serializers.ValidationError("Use a JPEG, PNG or WebP image.")
        if image.width * image.height > MAX_IMAGE_PIXELS:
            raise serializers.ValidationError("This image has too many pixels.")
        image = ImageOps.exif_transpose(image)
        image.thumbnail((2400, 2400))
        if kind == "JPEG" and image.mode != "RGB":
            image = image.convert("RGB")
        clean = Image.new(image.mode, image.size)
        if image.mode == "P":
            clean.putpalette(image.getpalette())
        clean.paste(image)
        output = io.BytesIO()
        clean.save(output, format=kind)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise serializers.ValidationError("This file is not a readable image.") from exc
    content = ContentFile(output.getvalue(), name=f"image.{IMAGE_FORMATS[kind]}")
    return content, clean.width, clean.height


def check_document(upload) -> str:
    """Accept only the listed types, and only when the content matches the extension."""
    if upload.size > MAX_DOCUMENT_BYTES:
        raise serializers.ValidationError("Choose a file of 10 MB or less.")
    extension = PurePosixPath(upload.name).suffix.lstrip(".").lower()
    head = upload.read(8)
    upload.seek(0)
    ok = False
    if extension == "pdf":
        ok = head.startswith(b"%PDF-")
    elif extension in ("jpg", "jpeg"):
        ok = head.startswith(b"\xff\xd8\xff")
    elif extension == "png":
        ok = head.startswith(b"\x89PNG\r\n\x1a\n")
    elif extension in ("docx", "xlsx"):
        try:
            with zipfile.ZipFile(upload) as archive:
                names = archive.namelist()
            folder = "word/" if extension == "docx" else "xl/"
            ok = "[Content_Types].xml" in names and any(n.startswith(folder) for n in names)
            ok = ok and not any(n.endswith("vbaProject.bin") for n in names)
        except zipfile.BadZipFile:
            ok = False
        upload.seek(0)
    if not ok:
        raise serializers.ValidationError("Use a real PDF, Word (.docx), Excel (.xlsx), JPEG or PNG file.")
    return extension


def serve(field_file, *, download_name: str | None = None, public: bool = False) -> FileResponse:
    if not field_file:
        raise Http404
    try:
        handle = field_file.open("rb")
    except FileNotFoundError as exc:
        raise Http404 from exc
    content_type = mimetypes.guess_type(download_name or field_file.name)[0] or "application/octet-stream"
    response = FileResponse(
        handle, content_type=content_type, as_attachment=bool(download_name), filename=download_name or ""
    )
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "public, max-age=3600" if public else "private, no-store"
    return response
