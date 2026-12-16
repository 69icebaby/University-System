from celery import shared_task

from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _
from django.utils.translation import override

from apps.notifications.models import Notification
from apps.enrollments.models import Enrollment
from apps.accounts.models import User
from .models import Course, CourseMaterial


def get_user_language(user: User) -> str:
    language = getattr(user, "preferred_language", "en")
    language = (language or "en").lower()

    if language == "kz":
        language = "kk"

    return language if language in ("en", "ru", "kk") else "en"


def get_translated_title(obj: Course | CourseMaterial, language: str) -> str:
    return getattr(obj, f"title_{language}", "") or obj.title


@shared_task
def notify_teacher_course_created(course_id: int) -> int:

    course = Course.objects.filter(
        id=course_id
    ).select_related("teacher").first()

    if not course:
        return 0

    language = get_user_language(course.teacher)

    with override(language):

        Notification.objects.get_or_create(
            recipient=course.teacher,
            title=_("Course created: {code}").format(
                code=course.code
            ),
            message=_("Your course '{title}' has been created.").format(
                title=get_translated_title(course, language)
            ),
        )

    return 1


@shared_task
def notify_students_new_material(material_id: int) -> int:

    material = CourseMaterial.objects.filter(
        id=material_id
    ).select_related("course").first()

    if not material:
        return 0

    enrollments = Enrollment.objects.filter(
        course_id=material.course_id,
        status=Enrollment.Status.APPROVED,
    ).select_related("student")

    count = 0

    for enrollment in enrollments:

        student = enrollment.student
        language = get_user_language(student)

        with override(language):

            notification, created = Notification.objects.get_or_create(
                recipient=student,
                title=_("New material #{id}").format(
                    id=material.id
                ),
                message=_(
                    "New material '{material}' is available in {course}."
                ).format(
                    material=get_translated_title(material, language),
                    course=get_translated_title(material.course, language),
                ),
            )

        count += int(created)

    return count


@shared_task
def deactivate_expired_courses() -> int:

    today = timezone.localdate()

    courses = Course.objects.filter(
        status=Course.Status.ACTIVE,
        end_date__lt=today,
    ).select_related("teacher")

    count = 0

    for course in courses:

        with transaction.atomic():

            course.status = Course.Status.INACTIVE
            course.save(update_fields=["status"])

            language = get_user_language(course.teacher)

            with override(language):

                Notification.objects.get_or_create(
                    recipient=course.teacher,
                    title=_("Course ended: {code}").format(
                        code=course.code
                    ),
                    message=_(
                        "The course '{title}' has ended and is now inactive."
                    ).format(
                        title=get_translated_title(course, language)
                    ),
                )

        count += 1

    return count
