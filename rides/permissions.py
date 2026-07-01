from rest_framework.permissions import BasePermission


class IsAdminUser(BasePermission):
    """Only allow users with role='admin' to access the API."""

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and getattr(request.user, "role", None) == "admin"
        )
