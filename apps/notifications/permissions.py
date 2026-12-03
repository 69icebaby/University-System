from django.utils.translation import gettext_lazy as _
from rest_framework.permissions import BasePermission


class NotificationPermission(BasePermission):
    message = _("You do not have permission to access this notification.")

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        return bool(
            request.user
            and request.user.is_authenticated
            and (
                request.user.is_staff
                or request.user.role == "admin"
                or obj.recipient_id == request.user.pk
            )
        )


class AnnouncementPermission(BasePermission):
    message = _("You do not have permission to manage announcements.")

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if view.action in {"create", "update", "partial_update", "destroy", "publish"}:
            return request.user.is_staff or request.user.role in {"teacher", "admin"}
        return True

    def has_object_permission(self, request, view, obj):
        if (
            request.user.is_staff
            or request.user.role == "admin"
            or obj.created_by_id == request.user.pk
        ):
            return True
        return request.method in {"GET", "HEAD", "OPTIONS"} and obj.is_published
