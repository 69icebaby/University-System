from typing import Any
from django.db.models import Q, Count, QuerySet
from django.http import JsonResponse, HttpRequest
from django.utils import timezone
from django.core.cache import cache
from .cache import get_list_cache_key
from settings.decorators import rate_limit
from django.db import transaction
from django.utils.translation import gettext as _
from apps.enrollments.models import Enrollment

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.request import Request
from rest_framework.serializers import BaseSerializer

from settings.api import ReadWriteSerializerMixin

from .models import CourseCategory, Course, CourseMaterial

from .tasks import (
    notify_teacher_course_created,
    notify_students_new_material,
)

from .serializers import (
    CourseCategoryReadSerializer,
    CourseCategoryWriteSerializer,
    CourseReadSerializer,
    CourseWriteSerializer,
    CourseMaterialReadSerializer,
    CourseMaterialWriteSerializer,
)

from .permissions import (
    CourseCategoryPermission,
    CoursePermission,
    CourseMaterialPermission,
    is_admin,
)


def courses_home(request: HttpRequest) -> JsonResponse:
    return JsonResponse({"message": _("Courses app is working")})


class CachedListMixin:
    def list(
        self, request: Request, *args: Any, **kwargs: Any
    ) -> Response:
        key = get_list_cache_key(request, self.__class__.__name__)

        cached_data = cache.get(key)

        if cached_data is not None:
            response = Response(cached_data)
            response["X-Cache"] = "HIT"
            return response
        response = super().list(request, *args, **kwargs)

        if response.status_code == 200:
            cache.set(key, response.data, timeout=300)
            response["X-Cache"] = "MISS"
        return response

    
class CourseCategoryViewSet(
    ReadWriteSerializerMixin,
    CachedListMixin,
    viewsets.ModelViewSet,
):

    queryset = CourseCategory.objects.all()
    serializer_class = CourseCategoryWriteSerializer
    read_serializer_class = CourseCategoryReadSerializer
    write_serializer_class = CourseCategoryWriteSerializer
    filterset_fields = ("name",)
    permission_classes = [CourseCategoryPermission]

    @rate_limit(scope="user", limit=10, period=60)
    def create(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().create(request, *args, **kwargs)


class CourseViewSet(
    ReadWriteSerializerMixin,
    CachedListMixin,
    viewsets.ModelViewSet,
):
    serializer_class = CourseWriteSerializer
    read_serializer_class = CourseReadSerializer
    write_serializer_class = CourseWriteSerializer
    filterset_fields = ("status", "category", "teacher", "semester", "code")
    permission_classes = [CoursePermission]

    def get_queryset(self) -> QuerySet[Course]:
        user = self.request.user
        queryset = Course.objects.select_related(
            "teacher", "category"
        ).annotate(
            students_count=Count(
                "enrollments",
                filter=Q(
                    enrollments__status=Enrollment.Status.APPROVED
                ),
                distinct=True,
            ),
            materials_count=Count(
                "materials",
                distinct=True,
            ),
        )

        if not user.is_authenticated:
            return queryset.none()

        if is_admin(user):
            return queryset

        if user.role == "teacher":
            return queryset.filter(
                Q(status=Course.Status.ACTIVE)
                | Q(teacher=user)
            )

        return queryset.filter(status=Course.Status.ACTIVE)

    def perform_create(self, serializer: BaseSerializer) -> None:

        course = serializer.save(
            teacher=self.request.user
        )

        transaction.on_commit(
            lambda: notify_teacher_course_created.delay(
                course.id
            )
        )

    @rate_limit(scope="user", limit=5, period=60)
    def create(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().create(request, *args, **kwargs)

    @action(
        detail=False,
        methods=["get"],
        url_path="my-courses"
    )
    def my_courses(self, request: Request) -> Response:
        user = request.user

        if is_admin(user):
            courses = self.get_queryset()

        elif user.role == "student":
            from apps.enrollments.models import Enrollment

            course_ids = Enrollment.objects.filter(
                student=user,
                status=Enrollment.Status.APPROVED,
            ).values_list("course_id", flat=True)

            courses = self.get_queryset().filter(
                id__in=course_ids
            )

        else:
            courses = self.get_queryset().filter(
                teacher=user
            )

        serializer = self.get_serializer(
            courses, many=True
        )

        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    @rate_limit(scope="user_or_ip", limit=10, period=60)
    def activate(self, request: Request, pk: str | None = None) -> Response:
        course = self.get_object()
        if (
            course.end_date
            and course.end_date < timezone.localdate()
        ):
            return Response(
                {"detail": _("Course has already ended.")},
                status=status.HTTP_400_BAD_REQUEST,
            )
        course.status = Course.Status.ACTIVE
        course.save(update_fields=["status"])

        return Response({
            "message": _("Course activated successfully."),
            "status": course.status,
        })

    @action(detail=True, methods=["post"])
    @rate_limit(scope="user_or_ip", limit=10, period=60)
    def deactivate(self, request: Request, pk: str | None = None) -> Response:
        course = self.get_object()
        course.status = Course.Status.INACTIVE
        course.save(update_fields=["status"])

        return Response({
            "message": _("Course deactivated successfully."),
            "status": course.status,
        })

    @action(detail=True, methods=["get"])
    def materials(self, request: Request, pk: str | None = None) -> Response:
        course = self.get_object()
        serializer = CourseMaterialReadSerializer(
            course.materials.all(), 
            many=True, 
            context=self.get_serializer_context(),
        )
        return Response(serializer.data)

class CourseMaterialViewSet(
    ReadWriteSerializerMixin,
    CachedListMixin,
    viewsets.ModelViewSet,
):
    serializer_class = CourseMaterialWriteSerializer
    read_serializer_class = CourseMaterialReadSerializer
    write_serializer_class = CourseMaterialWriteSerializer
    filterset_fields = ("course", "material_type")
    permission_classes = [CourseMaterialPermission]

    def get_queryset(self) -> QuerySet[CourseMaterial]:
        user = self.request.user
        queryset = CourseMaterial.objects.select_related(
            "course", "course__teacher")

        if not user.is_authenticated:
            return queryset.none()

        if is_admin(user):
            return queryset

        if user.role == "teacher":
            return queryset.filter(
                Q(course__status=Course.Status.ACTIVE)
                | Q(course__teacher=user)
            )

        return queryset.filter(course__status=Course.Status.ACTIVE)

    @rate_limit(scope="user", limit=10, period=60)
    def create(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer: BaseSerializer) -> None:

        material = serializer.save()

        transaction.on_commit(
            lambda: notify_students_new_material.delay(
                material.id
            )
        )
