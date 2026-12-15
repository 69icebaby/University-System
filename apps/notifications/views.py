import logging

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from kombu.exceptions import OperationalError
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from settings.api import ReadWriteSerializerMixin

from .models import Announcement, Notification
from .permissions import AnnouncementPermission, NotificationPermission
from .rate_limit import rate_limit
from .serializers import (
    AnnouncementReadSerializer,
    AnnouncementWriteSerializer,
    NotificationReadSerializer,
    NotificationWriteSerializer,
)
from .tasks import deliver_notification, distribute_announcement

logger = logging.getLogger(__name__)


def _enqueue_task(task, record_id: int, record_type: str) -> None:
    try:
        task.delay(record_id)
    except OperationalError:
        logger.exception(
            "Could not queue %s %s; it will be picked up by the periodic task",
            record_type,
            record_id,
        )


class NotificationViewSet(ReadWriteSerializerMixin, viewsets.ModelViewSet):
    serializer_class = NotificationWriteSerializer
    read_serializer_class = NotificationReadSerializer
    write_serializer_class = NotificationWriteSerializer
    read_actions = {"mark_read", "retry_delivery"}
    filterset_fields = (
        "recipient",
        "announcement",
        "is_read",
        "delivery_status",
    )
    permission_classes = [NotificationPermission]

    def get_queryset(self):
        notifications = Notification.objects.select_related("recipient", "announcement")
        if self.request.user.is_staff or self.request.user.role == "admin":
            return notifications
        return notifications.filter(recipient=self.request.user)

    @rate_limit(max_requests=30, period_seconds=60, scope="user_or_ip")
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        notification = serializer.save(recipient=self.request.user)
        transaction.on_commit(
            lambda: _enqueue_task(
                deliver_notification,
                notification.pk,
                "notification",
            )
        )

    @action(detail=True, methods=["post"], url_path="mark-read")
    def mark_read(self, request, pk=None):
        notification = self.get_object()
        notification.is_read = True
        notification.save(update_fields=["is_read"])
        return Response(
            self.get_serializer(notification).data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"], url_path="retry-delivery")
    @rate_limit(max_requests=5, period_seconds=60, scope="user_or_ip")
    def retry_delivery(self, request, pk=None):
        notification = self.get_object()
        if notification.delivery_status != Notification.DeliveryStatus.FAILED:
            return Response(
                {"detail": _("Only failed notifications can be retried.")},
                status=status.HTTP_409_CONFLICT,
            )

        notification.delivery_status = Notification.DeliveryStatus.PENDING
        notification.next_attempt_at = timezone.now()
        notification.last_delivery_error = ""
        notification.save(
            update_fields=[
                "delivery_status",
                "next_attempt_at",
                "last_delivery_error",
            ]
        )
        transaction.on_commit(
            lambda: _enqueue_task(
                deliver_notification,
                notification.pk,
                "notification",
            )
        )
        return Response(
            self.get_serializer(notification).data,
            status=status.HTTP_202_ACCEPTED,
        )


class AnnouncementViewSet(ReadWriteSerializerMixin, viewsets.ModelViewSet):
    serializer_class = AnnouncementWriteSerializer
    read_serializer_class = AnnouncementReadSerializer
    write_serializer_class = AnnouncementWriteSerializer
    read_actions = {"publish"}
    filterset_fields = ("created_by", "is_published")
    permission_classes = [AnnouncementPermission]

    def get_queryset(self):
        announcements = Announcement.objects.select_related("created_by")
        if self.request.user.is_staff or self.request.user.role == "admin":
            return announcements
        return announcements.filter(
            Q(is_published=True) | Q(created_by=self.request.user)
        )

    @rate_limit(max_requests=10, period_seconds=60, scope="user_or_ip")
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        announcement = serializer.save(created_by=self.request.user)
        if announcement.is_published:
            transaction.on_commit(
                lambda: _enqueue_task(
                    distribute_announcement,
                    announcement.pk,
                    "announcement distribution",
                )
            )

    def perform_update(self, serializer):
        was_published = serializer.instance.is_published
        announcement = serializer.save()
        if announcement.is_published and not was_published:
            transaction.on_commit(
                lambda: _enqueue_task(
                    distribute_announcement,
                    announcement.pk,
                    "announcement distribution",
                )
            )

    @action(detail=True, methods=["post"])
    @rate_limit(max_requests=10, period_seconds=60, scope="user_or_ip")
    def publish(self, request, pk=None):
        announcement = self.get_object()
        if not announcement.is_published:
            announcement.is_published = True
            announcement.save(update_fields=["is_published"])
        transaction.on_commit(
            lambda: _enqueue_task(
                distribute_announcement,
                announcement.pk,
                "announcement distribution",
            )
        )
        return Response(
            self.get_serializer(announcement).data,
            status=status.HTTP_200_OK,
        )
