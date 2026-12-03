from django.db.models import Q
from django.http import JsonResponse
from django.utils import timezone

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import CourseCategory, Course, CourseMaterial

from .serializers import (
    CourseCategorySerializer,
    CourseSerializer,
    CourseMaterialSerializer,
)

from .permissions import (
    CourseCategoryPermission,
    CoursePermission,
    CourseMaterialPermission,
    is_admin,
)

def courses_home(request):
    return JsonResponse({"message": "Courses app is working"})

class CourseCategoryViewSet(viewsets.ModelViewSet):
    queryset = CourseCategory.objects.all()
    serializer_class = CourseCategorySerializer
    permission_classes = [CourseCategoryPermission]


class CourseViewSet(viewsets.ModelViewSet):
    serializer_class = CourseSerializer
    permission_classes = [CoursePermission]

    def get_queryset(self):
        user = self.request.user
        queryset = Course.objects.select_related(
            "teacher", "category"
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

    def perform_create(self, serializer):
        serializer.save(teacher=self.request.user)

    @action(
        detail=False,
        methods=["get"],
        url_path="my-courses"
    )
    def my_courses(self, request):
        user = request.user

        if is_admin(user):
            courses = self.get_queryset()

        elif user.role == "student":
            from apps.enrollments.models import Enrollment

            names = Enrollment.objects.filter(
                student=user,
                status=Enrollment.Status.APPROVED,
            ).values_list("course_name", flat=True)

            courses = self.get_queryset().filter(
                title__in=names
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
    def activate(self, request, pk=None):
        course = self.get_object()
        if (
            course.end_date
            and course.end_date < timezone.localdate()
        ):
            return Response(
                {"detail": "Course has already ended."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        course.status = Course.Status.ACTIVE
        course.save(update_fields=["status"])

        return Response({
            "message": "Course activated successfully.",
            "status": course.status,
        })

    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        course = self.get_object()
        course.status = Course.Status.INACTIVE
        course.save(update_fields=["status"])

        return Response({
            "message": "Course deactivated successfully.",
            "status": course.status,
        })

    @action(detail=True, methods=["get"])
    def materials(self, request, pk=None):
        course = self.get_object()
        serializer = CourseMaterialSerializer(
            course.materials.all(), 
            many=True, 
            context=self.get_serializer_context(),
        )
        return Response(serializer.data)

class CourseMaterialViewSet(viewsets.ModelViewSet):
    serializer_class = CourseMaterialSerializer
    permission_classes = [CourseMaterialPermission]

    def get_queryset(self):
        user = self.request.user
        queryset = CourseMaterial.objects.select_related("course", "course__teacher")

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
