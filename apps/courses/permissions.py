from django.contrib.auth.models import AnonymousUser
from rest_framework.permissions import BasePermission, SAFE_METHODS
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.accounts.models import User

from .models import Course, CourseCategory, CourseMaterial


def is_admin(user: User | AnonymousUser) -> bool:
    return (
        user.is_authenticated
        and (
            user.is_superuser
            or getattr(user, "role", None) == "admin"
        )
    )


class CourseCategoryPermission(BasePermission):
    def has_permission(
        self, request: Request, view: APIView
    ) -> bool:
        if not request.user.is_authenticated:
            return False

        if request.method in SAFE_METHODS:
            return True

        return is_admin(request.user)

    def has_object_permission(
        self, request: Request, view: APIView, obj: CourseCategory
    ) -> bool:
        if request.method in SAFE_METHODS:
            return True

        return is_admin(request.user)


class CoursePermission(BasePermission):
    def has_permission(
        self, request: Request, view: APIView
    ) -> bool:
        user = request.user

        if not user.is_authenticated:
            return False

        if request.method in SAFE_METHODS:
            return True

        return is_admin(user) or user.role == "teacher"

    def has_object_permission(
        self, request: Request, view: APIView, obj: Course
    ) -> bool:
        user = request.user

        if is_admin(user):
            return True

        if request.method in SAFE_METHODS:
            return (
                obj.status == Course.Status.ACTIVE
                or obj.teacher_id == user.id
            )

        return (
            user.role == "teacher"
            and obj.teacher_id == user.id
        )


class CourseMaterialPermission(BasePermission):
    def has_permission(
        self, request: Request, view: APIView
    ) -> bool:
        user = request.user

        if not user.is_authenticated:
            return False

        if request.method in SAFE_METHODS:
            return True

        return is_admin(user) or user.role == "teacher"

    def has_object_permission(
        self, request: Request, view: APIView, obj: CourseMaterial
    ) -> bool:
        user = request.user

        if is_admin(user):
            return True

        if request.method in SAFE_METHODS:
            return (
                obj.course.status == Course.Status.ACTIVE
                or obj.course.teacher_id == user.id
            )

        return (
            user.role == "teacher"
            and obj.course.teacher_id == user.id
        )
