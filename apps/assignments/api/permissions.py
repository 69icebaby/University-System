
from rest_framework.permissions import BasePermission, SAFE_METHODS

from apps.enrollments.models import Enrollment


class AssignmentPermission(BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False

        if request.method in SAFE_METHODS:
            return request.user.role in ["student", "teacher", "admin"]

        return request.user.role in ["teacher", "admin"]

    def has_object_permission(self, request, view, obj):
        user = request.user

        if user.role == "admin":
            return True

        if user.role == "teacher":
            return obj.course.teacher_id == user.id

        if user.role == "student":
            return (
                request.method in SAFE_METHODS
                and Enrollment.objects.filter(
                    student=user,
                    course=obj.course,
                    status=Enrollment.Status.APPROVED,
                ).exists()
            )

        return False


class IsSubmissionOwnerOrTeacher(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role in ["student", "teacher", "admin"]
        )

    def has_object_permission(self, request, view, obj):
        user = request.user

        if user.role == "admin":
            return True

        submission = getattr(obj, "submission", obj)

        if user.role == "teacher":
            return (
                request.method in SAFE_METHODS
                and submission.assignment.course.teacher_id == user.id
            )

        if user.role == "student":
            return (
                submission.student.user_id == user.id
                and request.method in SAFE_METHODS + ("PUT", "PATCH")
            )

        return False


class GradePermission(BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False

        if request.method in SAFE_METHODS:
            return request.user.role in ["student", "teacher", "admin"]

        return request.user.role == "teacher"

    def has_object_permission(self, request, view, obj):
        user = request.user

        if user.role == "admin":
            return request.method in SAFE_METHODS

        submission = obj.submission

        if user.role == "teacher":
            return submission.assignment.course.teacher_id == user.id

        if user.role == "student":
            return (
                request.method in SAFE_METHODS
                and hasattr(user, "student_profile")
                and submission.student_id == user.student_profile.id
            )

        return False
