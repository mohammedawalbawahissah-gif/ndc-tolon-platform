import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower


class User(AbstractUser):
    """Officer account. Members of the constituency never log in.

    Defined before the first migration because Django cannot easily swap the
    user model later. `username` is the login identifier; whether that is an
    email address or a phone number is decided in Milestone 1.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta(AbstractUser.Meta):
        constraints = [
            models.UniqueConstraint(Lower("username"), name="accounts_user_username_ci_unique"),
        ]
