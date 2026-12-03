from datetime import timedelta
import logging

from celery import shared_task
from django.apps import apps
from django.utils import timezone
from django.utils.translation import gettext as _

logger = logging.getLogger(__name__)


@shared_task
def process_enrollment_status_change(enrollment_id: int, previous_status: str) -> dict:
    Enrollment = apps.get_model("enrollments", "Enrollment")
    enrollment = Enrollment.objects.select_related("student", "course").filter(pk=enrollment_id).first()
    if not enrollment:
        logger.warning(
            _(
                "Enrollment %(enrollment_id)s not found for status transition from %(previous_status)s"
            ),
            {
                "enrollment_id": enrollment_id,
                "previous_status": previous_status,
            },
        )
        return {"enrollment_id": enrollment_id, "status": "missing"}

    logger.info(
        _(
            "Enrollment %(enrollment_id)s changed status: %(previous_status)s -> %(current_status)s (student=%(student_id)s, course=%(course_id)s)"
        ),
        {
            "enrollment_id": enrollment.id,
            "previous_status": previous_status,
            "current_status": enrollment.status,
            "student_id": enrollment.student_id,
            "course_id": enrollment.course_id,
        },
    )
    return {
        "enrollment_id": enrollment.id,
        "previous_status": previous_status,
        "current_status": enrollment.status,
    }


@shared_task
def recalculate_course_enrollment_stats(course_id: int) -> dict:
    Enrollment = apps.get_model("enrollments", "Enrollment")
    qs = Enrollment.objects.filter(course_id=course_id)

    total_count = qs.count()
    approved_count = qs.filter(status=Enrollment.Status.APPROVED).count()
    pending_count = qs.filter(status=Enrollment.Status.PENDING).count()
    rejected_count = qs.filter(status=Enrollment.Status.REJECTED).count()
    cancelled_count = qs.filter(status=Enrollment.Status.CANCELLED).count()

    stats = {
        "course_id": course_id,
        "total": total_count,
        "approved": approved_count,
        "pending": pending_count,
        "rejected": rejected_count,
        "cancelled": cancelled_count,
    }
    logger.info(
        _("Recalculated enrollment stats for course %(course_id)s: %(stats)s"),
        {
            "course_id": course_id,
            "stats": stats,
        },
    )
    return stats


@shared_task
def expire_stale_pending_enrollments(days: int = 14) -> dict:
    Enrollment = apps.get_model("enrollments", "Enrollment")
    cutoff = timezone.now() - timedelta(days=days)

    stale_qs = Enrollment.objects.filter(
        status=Enrollment.Status.PENDING,
        enrolled_at__lt=cutoff,
    )
    affected_course_ids = list(stale_qs.values_list("course_id", flat=True).distinct())
    expired_count = stale_qs.update(status=Enrollment.Status.CANCELLED)

    for course_id in affected_course_ids:
        recalculate_course_enrollment_stats.delay(course_id)

    logger.info(
        _("Expired %(expired_count)s stale pending enrollments older than %(days)s days"),
        {
            "expired_count": expired_count,
            "days": days,
        },
    )
    return {
        "expired_count": expired_count,
        "days": days,
        "courses_updated": affected_course_ids,
    }