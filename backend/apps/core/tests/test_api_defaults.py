from django.test import SimpleTestCase
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory


@api_view(["GET"])
def unguarded_view(request):
    return Response({})


@api_view(["POST"])
def validating_view(request):
    class NameSerializer(serializers.Serializer):
        name = serializers.CharField()

    NameSerializer(data=request.data).is_valid(raise_exception=True)
    return Response({})


class ApiDefaultTests(SimpleTestCase):
    factory = APIRequestFactory()

    def test_views_are_closed_to_anonymous_users_by_default(self):
        response = unguarded_view(self.factory.get("/"))
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.data["code"], "not_authenticated")

    def test_validation_errors_use_the_standard_shape(self):
        from rest_framework.permissions import AllowAny

        validating_view.cls.permission_classes = [AllowAny]
        response = validating_view(self.factory.post("/", {}, format="json"))
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["code"], "invalid")
        self.assertIn("name", response.data["fields"])
