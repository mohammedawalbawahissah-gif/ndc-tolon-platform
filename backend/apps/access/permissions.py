from rest_framework.permissions import BasePermission

from apps.accounts import two_factor

from . import services


class IsReadyOfficer(BasePermission):
    """Default for every endpoint: signed in and not holding a temporary password."""

    message = "Change your temporary password first."

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated and user.is_active):
            return False
        if user.must_change_password:
            return False
        if two_factor.must_enrol(user):
            self.message = "Set up two-step sign-in first."
            return False
        return True


class ScopedPermissions(IsReadyOfficer):
    """Checks the view's `required_permissions[action]`. Unlisted actions are refused.

    This only answers "may they do this at all". The view's queryset must also
    filter by scope, so records outside it return 404.
    """

    message = "You do not have permission to do this."

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        action = getattr(view, "action", None)
        perm = view.required_permissions.get(action)
        if perm is None:
            # Let DRF answer 405 for methods the view does not offer.
            return action is None
        constituency_only = getattr(view, "constituency_only", False) or action in getattr(
            view, "constituency_only_actions", ()
        )
        check = (
            services.has_constituency_permission if constituency_only else services.has_permission_anywhere
        )
        return check(request.user, perm)
