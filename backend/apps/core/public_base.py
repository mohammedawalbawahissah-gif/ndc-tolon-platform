"""Base for the anonymous website endpoints. Only approved, public data may be returned."""

from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from .models import Language


class PublicView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @property
    def language(self) -> str:
        value = self.request.query_params.get("lang", "")
        return value if value in Language.values else Language.ENGLISH.value
