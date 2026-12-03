from datetime import timedelta
import logging

from celery import shared_task
from django.core.cache import cache
from django.db import DatabaseError
from django.utils import timezone

from .models import Enrollment, Schedule

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def process_enrollment_status_change(
    self,
    enrollment_id: int,
    previous_status: str | None = None,
) -> dict:
    """
    On-demand task: processes status changes on an Enrollment, updates cached
    approved-student count for the course in Redis, and triggers notification logic.
    """
    try:
        enrollment = Enrollment.objects.select_related("student", "course").get(pk=enrollment_id)
    except Enrollment.DoesNotExist:
        return {"status": "missing", "enrollment_id": enrollment_id}
    except DatabaseError as exc:
        raise self.retry(exc=exc)

    approved_count = Enrollment.objects.filter(
        course_id=enrollment.course_id,
        status=Enrollment.Status.APPROVED,
    ).count()

    cache_key = f"enrollments:course:{enrollment.course_id}:approved_count"
    cache.set(cache_key, approved_count, timeout=3600)

    notified = False
    try:
        from apps.notifications.models import Notification

        message = (
            f"Enrollment for '{enrollment.course}' changed from "
            f"{previous_status or 'unknown'} to {enrollment.status}."
        )
        if hasattr(Notification, "recipient"):
            Notification.objects.create(recipient=enrollment.student, message=message)
            notified = True
        elif hasattr(Notification, "user"):
            Notification.objects.create(user=enrollment.student, message=message)
            notified = True
    except ImportError:
        notified = False
    except Exception as exc:
        logger.warning(
            "Failed to create notification for enrollment %s: %s",
            enrollment.id,
            exc,
        )
        notified = False

    return {
        "enrollment_id": enrollment.id,
        "course_id": enrollment.course_id,
        "previous_status": previous_status,
        "current_status": enrollment.status,
        "approved_count": approved_count,
        "notified": notified,
    }


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def recalculate_course_enrollment_stats(self, course_id: int) -> dict:
    """
    On-demand task: aggregates enrollment counts by status and weekly schedule
    session count for a course, storing the summary in Redis.
    """
    try:
        qs = Enrollment.objects.filter(course_id=course_id)
        stats = {
            "course_id": course_id,
            "total": qs.count(),
            "pending": qs.filter(status=Enrollment.Status.PENDING).count(),
            "approved": qs.filter(status=Enrollment.Status.APPROVED).count(),
            "rejected": qs.filter(status=Enrollment.Status.REJECTED).count(),
            "cancelled": qs.filter(status=Enrollment.Status.CANCELLED).count(),
            "schedule_slots": Schedule.objects.filter(course_id=course_id).count(),
        }
    except DatabaseError as exc:
        raise self.retry(exc=exc)

    cache.set(f"enrollments:course:{course_id}:stats", stats, timeout=1800)
    return stats


@shared_task
def expire_stale_pending_enrollments(hours: int = 48) -> dict:
    """
    Periodic task: cancels pending enrollments older than `hours` so stale
    requests do not stay stuck indefinitely.
    """
    cutoff = timezone.now() - timedelta(hours=hours)
    stale_qs = Enrollment.objects.filter(
        status=Enrollment.Status.PENDING,
        enrolled_at__lt=cutoff,
    )
    affected_course_ids = list(
        stale_qs.values_list("course_id", flat=True).distinct()
    )
    cancelled_count = stale_qs.update(status=Enrollment.Status.CANCELLED)

    for course_id in affected_course_ids:
        recalculate_course_enrollment_stats.delay(course_id)

    return {
        "cancelled_count": cancelled_count,
        "cutoff_hours": hours,
        "affected_courses": len(affected_course_ids),
    }