from rest_framework import serializers

from .models import Announcement, Notification


class NotificationSerializer(serializers.ModelSerializer):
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
