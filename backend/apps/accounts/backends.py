from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.utils import timezone

from .identifiers import normalize_identifier


class EmailOrPhoneBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        User = get_user_model()
        if username is None or password is None:
            return None
        parsed = normalize_identifier(username)
        user = User.objects.filter(**{parsed[0]: parsed[1]}).first() if parsed else None
        if user is None:
            User().set_password(password)  # same work as a real check, to hide which accounts exist
            return None
        if not (user.check_password(password) and self.user_can_authenticate(user)):
            return None
        expires = user.temporary_password_expires_at
        if user.must_change_password and expires and expires <= timezone.now():
            return None
        return user
