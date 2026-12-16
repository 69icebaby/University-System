from django.urls import reverse

from apps.accounts.models import StudentProfile
from apps.assignments.models import Assignment
from apps.courses.models import Course
from apps.enrollments.models import Enrollment


def dashboard_callback(request, context):
    context.update(
        {
            "students_count": StudentProfile.objects.count(),
            "courses_count": Course.objects.count(),
            "enrollments_count": Enrollment.objects.count(),
            "assignments_count": Assignment.objects.count(),
            "students_url": reverse("admin:accounts_studentprofile_changelist"),
            "courses_url": reverse("admin:courses_course_changelist"),
            "enrollments_url": reverse("admin:enrollments_enrollment_changelist"),
            "assignments_url": reverse("admin:assignments_assignment_changelist"),
        }
    )
    return context
