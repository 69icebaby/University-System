from datetime import timedelta

from celery import shared_task
from django.utils import timezone
from django.utils.translation import override
from django.utils.translation import gettext as _

from apps.enrollments.models import Enrollment
from apps.notifications.models import Notification

from .models import Assignment, Grade


def get_user_language(user):
    language = getattr(user, "preferred_language", "en")
    language = (language or "en").lower()

    if language == "kz":
        language = "kk"

    return language if language in ("en", "ru", "kk") else "en"


@shared_task
def notify_upcoming_assignment_deadlines():
    now = timezone.now()
    deadline = now + timedelta(hours=24)

    assignments = Assignment.objects.filter(
        due_date__gt=now,
        due_date__lte=deadline,
    ).select_related("course")

    count = 0

    for assignment in assignments:
        enrollments = Enrollment.objects.filter(
            course=assignment.course,
            status=Enrollment.Status.APPROVED,
        ).select_related("student")

        for enrollment in enrollments:
            student = enrollment.student
            language = get_user_language(student)

            with override(language):
                notification, created = Notification.objects.get_or_create(
                    recipient=student,
                    title=_("Assignment deadline: {id}").format(id=assignment.id),
                    message=_(
                        "The assignment '{title}' is due on {due_date}."
                    ).format(
                        title=assignment.title,
                        due_date=timezone.localtime(
                            assignment.due_date
                        ).strftime("%Y-%m-%d %H:%M"),
                    ),
                )

            count += int(created)

    return count


@shared_task
def notify_student_graded(grade_id):
    grade = Grade.objects.filter(
        pk=grade_id
    ).select_related(
        "submission__student__user",
        "submission__assignment",
    ).first()

    if grade is None:
        return 0

    student = grade.submission.student.user
    assignment = grade.submission.assignment
    language = get_user_language(student)

    with override(language):
        notification, created = Notification.objects.get_or_create(
            recipient=student,
            title=_("Grade published: {id}").format(id=grade.id),
            message=_(
                "Your submission for '{title}' has been graded. Score: {score}/{maximum}."
            ).format(
                title=assignment.title,
                score=grade.score,
                maximum=assignment.max_score,
            ),
        )

    return int(created)
