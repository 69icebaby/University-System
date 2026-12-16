from datetime import timedelta
from unittest.mock import patch

from celery.exceptions import Retry
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from .models import Announcement, Notification
from .tasks import deliver_notification, distribute_announcement, maintain_notifications

TEST_CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "notification-tests",
    }
}


@override_settings(CACHES=TEST_CACHES)
class NotificationAPITests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            username="student",
            password="test-password",
            email="student@example.com",
        )
        self.other_user = User.objects.create_user(
            username="other",
            password="test-password",
            email="other@example.com",
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_notification_crud_is_limited_to_the_recipient(self):
        own_notification = Notification.objects.create(
            recipient=self.user,
            title="Own",
            message="Visible to recipient",
        )
        private_notification = Notification.objects.create(
            recipient=self.other_user,
            title="Private",
            message="Not visible to another user",
        )

        response = self.client.get(reverse("notifications:notification-list"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item["id"] for item in response.data["results"]],
            [own_notification.pk],
        )
        self.assertEqual(
            self.client.get(
                reverse(
                    "notifications:notification-detail",
                    args=[private_notification.pk],
                )
            ).status_code,
            404,
        )
        read_response = self.client.post(
            reverse(
                "notifications:notification-mark-read",
                args=[own_notification.pk],
            )
        )
        self.assertEqual(read_response.status_code, 200)
        own_notification.refresh_from_db()
        self.assertTrue(own_notification.is_read)

    def test_students_cannot_create_announcements(self):
        response = self.client.post(
            reverse("notifications:announcement-list"),
            {"title": "Notice", "body": "Important update"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_teacher_can_create_announcement_and_queue_distribution(self):
        teacher = User.objects.create_user(
            username="teacher",
            password="test-password",
            email="teacher@example.com",
            role=User.Role.TEACHER,
        )
        self.client.force_authenticate(teacher)

        with patch(
            "apps.notifications.views.distribute_announcement.delay"
        ) as enqueue:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(
                    reverse("notifications:announcement-list"),
                    {"title": "Schedule update", "body": "Room changed"},
                    format="json",
                )

        self.assertEqual(response.status_code, 201)
        announcement = Announcement.objects.get(pk=response.data["id"])
        self.assertEqual(announcement.created_by, teacher)
        enqueue.assert_called_once_with(announcement.pk)

    def test_failed_notification_can_be_retried_only_by_its_recipient(self):
        notification = Notification.objects.create(
            recipient=self.user,
            title="Retry",
            message="Retry this delivery",
            delivery_status=Notification.DeliveryStatus.FAILED,
            last_delivery_error="Temporary email issue",
        )
        self.client.force_authenticate(self.other_user)
        hidden = self.client.post(
            reverse(
                "notifications:notification-retry-delivery",
                args=[notification.pk],
            )
        )
        self.assertEqual(hidden.status_code, 404)

        self.client.force_authenticate(self.user)
        with patch("apps.notifications.views.deliver_notification.delay") as enqueue:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(
                    reverse(
                        "notifications:notification-retry-delivery",
                        args=[notification.pk],
                    )
                )

        self.assertEqual(response.status_code, 202)
        notification.refresh_from_db()
        self.assertEqual(
            notification.delivery_status,
            Notification.DeliveryStatus.PENDING,
        )
        self.assertEqual(notification.last_delivery_error, "")
        enqueue.assert_called_once_with(notification.pk)

    def test_validation_messages_follow_preferred_language(self):
        self.user.preferred_language = User.Language.RU
        self.user.save(update_fields=["preferred_language"])
        client = APIClient()
        client.force_login(self.user)

        response = client.post(
            reverse("notifications:notification-list"),
            {"title": "", "message": "A message"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["title"][0], "Это поле не может быть пустым.")

    def test_permission_errors_follow_preferred_language(self):
        self.user.preferred_language = User.Language.KK
        self.user.save(update_fields=["preferred_language"])
        client = APIClient()
        client.force_login(self.user)

        response = client.post(
            reverse("notifications:announcement-list"),
            {"title": "Notice", "body": "Update"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.data["detail"],
            "Хабарландыруларды басқаруға рұқсатыңыз жоқ.",
        )


@override_settings(CACHES=TEST_CACHES)
class NotificationTaskTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            username="recipient",
            password="test-password",
            email="recipient@example.com",
        )
        self.notification = Notification.objects.create(
            recipient=self.user,
            title="Course update",
            message="A course has been updated.",
        )

    @patch("apps.notifications.tasks.send_mail", return_value=1)
    def test_delivery_marks_notification_sent(self, send_mail):
        deliver_notification.run(self.notification.pk)

        self.notification.refresh_from_db()
        self.assertEqual(
            self.notification.delivery_status,
            Notification.DeliveryStatus.SENT,
        )
        self.assertEqual(self.notification.delivery_attempts, 1)
        self.assertIsNotNone(self.notification.delivered_at)
        send_mail.assert_called_once_with(
            subject="Course update",
            message="A course has been updated.",
            from_email="notifications@university.local",
            recipient_list=["recipient@example.com"],
            fail_silently=False,
        )

    @patch("apps.notifications.tasks.send_mail", side_effect=OSError("SMTP unavailable"))
    def test_delivery_failure_records_localized_error_and_retries(self, send_mail):
        self.user.preferred_language = User.Language.KK
        self.user.save(update_fields=["preferred_language"])
        with patch.object(deliver_notification, "retry", side_effect=Retry()):
            with self.assertRaises(Retry):
                deliver_notification.run(self.notification.pk)

        self.notification.refresh_from_db()
        self.assertEqual(
            self.notification.delivery_status,
            Notification.DeliveryStatus.PENDING,
        )
        self.assertEqual(self.notification.delivery_attempts, 1)
        self.assertIsNotNone(self.notification.next_attempt_at)
        self.assertEqual(
            self.notification.last_delivery_error,
            "Хабарландыруды электрондық поштаға жіберу сәтсіз аяқталды. Қайта жіберіледі.",
        )
        send_mail.assert_called_once()

    @patch("apps.notifications.tasks.deliver_notification.delay")
    def test_announcement_distribution_is_idempotent_and_preserves_authored_text(
        self,
        enqueue,
    ):
        recipient = User.objects.create_user(
            username="announcement-recipient",
            password="test-password",
            email="announcement-recipient@example.com",
            preferred_language=User.Language.RU,
        )
        inactive_user = User.objects.create_user(
            username="inactive",
            password="test-password",
            email="inactive@example.com",
            is_active=False,
        )
        announcement = Announcement.objects.create(
            title="Авторский текст объявления",
            body="Бұл хабарландыру автор жазған мәтін.",
            created_by=self.user,
        )

        distribute_announcement.run(announcement.pk)
        distribute_announcement.run(announcement.pk)

        self.assertEqual(
            Notification.objects.filter(announcement=announcement).count(),
            1,
        )
        notification = Notification.objects.get(announcement=announcement)
        self.assertEqual(notification.recipient, recipient)
        self.assertEqual(notification.title, announcement.title)
        self.assertEqual(notification.message, announcement.body)
        self.assertFalse(
            Notification.objects.filter(
                announcement=announcement,
                recipient=inactive_user,
            ).exists()
        )
        self.assertEqual(enqueue.call_count, 2)

    @patch("apps.notifications.tasks.deliver_notification.delay")
    def test_periodic_maintenance_removes_old_read_notifications_and_requeues_stale(
        self,
        enqueue,
    ):
        old_read = Notification.objects.create(
            recipient=self.user,
            title="Old read",
            message="Expired",
            is_read=True,
        )
        stale_pending = Notification.objects.create(
            recipient=self.user,
            title="Needs delivery",
            message="Still pending",
        )
        Notification.objects.filter(pk=old_read.pk).update(
            created_at=timezone.now() - timedelta(days=91)
        )
        Notification.objects.filter(pk=stale_pending.pk).update(
            created_at=timezone.now() - timedelta(minutes=6)
        )

        result = maintain_notifications.run()

        self.assertFalse(Notification.objects.filter(pk=old_read.pk).exists())
        enqueue.assert_called_once_with(stale_pending.pk)
        self.assertEqual(result, {"deleted": 1, "queued": 1})
