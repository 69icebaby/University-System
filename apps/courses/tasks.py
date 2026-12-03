from celery import shared_task

from apps.notifications.models import Notification
from apps.enrollments.models import Enrollment

from .models import Course, CourseMaterial

from django.db import transaction
from django.utils import timezone


@shared_task
def notify_teacher_course_created(course_id):
    course = Course.objects.filter(
        id=course_id
    ).select_related("teacher").first()

    if not course:
        return 0
    
    Notification.objects.get_or_create(
        recipient=course.teacher,
        title=f"Course created: {course.code}",
        message=f"Your course '{course.title}' has been created.",
    )

    return 1

@shared_task
def notify_students_new_material(material_id):
    material = CourseMaterial.objects.filter(
        id=material_id
    ).select_related("course").first()

    if not material:
        return 0

    enrollments = Enrollment.objects.filter(
        course_name=material.course.title,
        status=Enrollment.Status.APPROVED,
    ).values_list("student_id", flat=True).distinct()

    count = 0

    for student_id in enrollments:

        _, created = Notification.objects.get_or_create(
            recipient_id=student_id,
            title=f"New material #{material.id}",
            message=(
                f"New material '{material.title}' "
                f"is available in {material.course.title}."
            ),
        )

        count += int(created)

    return count

@shared_task
def deactivate_expired_courses():
    today = timezone.localdate()
    courses = Course.objects.filter(
        end_date__lt=today,
        status=Course.Status.ACTIVE
    )

    count = 0

    for course in courses:
        with transaction.atomic():
            course.status = Course.Status.INACTIVE
            course.save(update_fields=["status"])
            Notification.objects.get_or_create(
                recipient=course.teacher,
                title=f"Course ended: {course.code}",
                message=(
                    f"Your course '{course.title}' has ended and is now inactive."
                ),
            )
        count += 1

    return count