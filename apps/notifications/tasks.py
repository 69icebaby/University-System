import logging
import smtplib
from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db.models import F, Q
from django.utils import timezone
from django.utils import translation
from django.utils.translation import gettext as _
from kombu.exceptions import OperationalError

from .models import Announcement, Notification

logger = logging.getLogger(__name__)
User = get_user_model()


class NotificationDeliveryError(Exception):
    pass


@shared_task(bind=True, max_retries=3)
def deliver_notification(self, notification_id: int) -> None:
    now = timezone.now()
    claimed = Notification.objects.filter(
        pk=notification_id,
        delivery_status=Notification.DeliveryStatus.PENDING,
    ).update(
        delivery_status=Notification.DeliveryStatus.SENDING,
        delivery_started_at=now,
        delivery_attempts=F("delivery_attempts") + 1,
        next_attempt_at=None,
    )
    if not claimed:
        return

    notification = Notification.objects.select_related("recipient").get(
        pk=notification_id
    )
    recipient_email = notification.recipient.email
    if not recipient_email:
        with translation.override(notification.recipient.preferred_language):
            error_message = _("Recipient has no email address.")
        Notification.objects.filter(pk=notification_id).update(
            delivery_status=Notification.DeliveryStatus.FAILED,
            delivery_started_at=None,
            last_delivery_error=error_message,
        )
        return

    countdown = 60 * (2 ** self.request.retries)
    try:
        sent_count = send_mail(
            subject=notification.title,
            message=notification.message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient_email],
            fail_silently=False,
        )
        if sent_count != 1:
            raise NotificationDeliveryError("Email backend did not accept the message.")
    except (OSError, smtplib.SMTPException, NotificationDeliveryError) as error:
        will_retry = self.request.retries < self.max_retries
        with translation.override(notification.recipient.preferred_language):
            error_message = (
                _("Email delivery failed. It will be retried.")
                if will_retry
                else _("Email delivery failed after the maximum number of attempts.")
            )
        Notification.objects.filter(pk=notification_id).update(
            delivery_status=(
                Notification.DeliveryStatus.PENDING
                if will_retry
                else Notification.DeliveryStatus.FAILED
            ),
            delivery_started_at=None,
            next_attempt_at=(
                timezone.now() + timedelta(seconds=countdown)
                if will_retry
                else None
            ),
            last_delivery_error=error_message,
        )
        logger.warning(
            "Notification %s delivery failed on attempt %s",
            notification_id,
            notification.delivery_attempts,
            exc_info=True,
        )
        if not will_retry:
            raise
        raise self.retry(exc=error, countdown=countdown)

    Notification.objects.filter(pk=notification_id).update(
        delivery_status=Notification.DeliveryStatus.SENT,
        delivery_started_at=None,
        delivered_at=timezone.now(),
        last_delivery_error="",
    )


@shared_task(
    autoretry_for=(OperationalError,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 5},
)
def distribute_announcement(announcement_id: int) -> None:
    announcement = Announcement.objects.filter(
        pk=announcement_id,
        is_published=True,
    ).first()
    if announcement is None:
        return

    users = User.objects.filter(is_active=True).exclude(
        pk=announcement.created_by_id
    ).only("pk")
    for user in users.iterator(chunk_size=500):
        notification, _ = Notification.objects.get_or_create(
            announcement=announcement,
            recipient=user,
            defaults={
                "title": announcement.title,
                "message": announcement.body,
            },
        )
        if notification.delivery_status != Notification.DeliveryStatus.SENT:
            deliver_notification.delay(notification.pk)

    Announcement.objects.filter(pk=announcement_id).update(
        distribution_completed_at=timezone.now()
    )


@shared_task
def maintain_notifications() -> dict[str, int]:
    now = timezone.now()
    expiration_date = now - timedelta(days=90)
    deleted_count, _ = Notification.objects.filter(
        is_read=True,
        created_at__lt=expiration_date,
    ).delete()

    stale_delivery_time = now - timedelta(minutes=10)
    stale_sending = Notification.objects.filter(
        delivery_status=Notification.DeliveryStatus.SENDING,
        delivery_started_at__lt=stale_delivery_time,
    )
    stale_sending.update(
        delivery_status=Notification.DeliveryStatus.PENDING,
        delivery_started_at=None,
        next_attempt_at=now,
    )

    due_notifications = Notification.objects.filter(
        delivery_status=Notification.DeliveryStatus.PENDING,
    ).filter(
        Q(next_attempt_at__lte=now)
        | Q(next_attempt_at__isnull=True, created_at__lt=now - timedelta(minutes=5))
    )
    queued_count = 0
    for notification_id in due_notifications.values_list("pk", flat=True).iterator(
        chunk_size=500
    ):
        deliver_notification.delay(notification_id)
        queued_count += 1

    return {"deleted": deleted_count, "queued": queued_count}
