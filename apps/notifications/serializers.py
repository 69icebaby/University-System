from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from .models import Announcement, Notification

TEXT_ERROR_MESSAGES = {
    "blank": _("This field may not be blank."),
    "invalid": _("Not a valid string."),
    "max_length": _("Ensure this field has no more than {max_length} characters."),
    "required": _("This field is required."),
}


class NotificationSerializer(serializers.ModelSerializer):
    title = serializers.CharField(max_length=200, error_messages=TEXT_ERROR_MESSAGES)
    message = serializers.CharField(error_messages=TEXT_ERROR_MESSAGES)

    class Meta:
        model = Notification
        fields = (
            "id",
            "recipient",
            "announcement",
            "title",
            "message",
            "is_read",
            "delivery_status",
            "delivery_attempts",
            "delivered_at",
            "last_delivery_error",
            "created_at",
        )
        read_only_fields = (
            "id",
            "recipient",
            "announcement",
            "delivery_status",
            "delivery_attempts",
            "delivered_at",
            "last_delivery_error",
            "created_at",
        )


class AnnouncementSerializer(serializers.ModelSerializer):
    title = serializers.CharField(max_length=200, error_messages=TEXT_ERROR_MESSAGES)
    body = serializers.CharField(error_messages=TEXT_ERROR_MESSAGES)

    class Meta:
        model = Announcement
        fields = (
            "id",
            "title",
            "body",
            "created_by",
            "is_published",
            "distribution_completed_at",
            "created_at",
        )
        read_only_fields = (
            "id",
            "created_by",
            "distribution_completed_at",
            "created_at",
        )
