from django.db import transaction
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from settings.api import ReadWriteSerializerMixin

from .models import Enrollment, Group, Schedule
from .permissions import CanCreateOrModifyEnrollment, IsStaffOrReadOnly
from .serializers import (
    EnrollmentReadSerializer,
    EnrollmentWriteSerializer,
    GroupReadSerializer,
    GroupWriteSerializer,
    ScheduleReadSerializer,
    ScheduleWriteSerializer,
)
from .tasks import process_enrollment_status_change, recalculate_course_enrollment_stats


class GroupViewSet(ReadWriteSerializerMixin, viewsets.ModelViewSet):
    queryset = Group.objects.order_by("id")
    serializer_class = GroupWriteSerializer
    read_serializer_class = GroupReadSerializer
    write_serializer_class = GroupWriteSerializer
    filterset_fields = ("name", "specialty")
    permission_classes = [IsStaffOrReadOnly]


class ScheduleViewSet(ReadWriteSerializerMixin, viewsets.ModelViewSet):
    queryset = Schedule.objects.select_related("course").order_by("id")
    serializer_class = ScheduleWriteSerializer
    read_serializer_class = ScheduleReadSerializer
    write_serializer_class = ScheduleWriteSerializer
    filterset_fields = ("course", "day_of_week", "classroom")
    permission_classes = [IsStaffOrReadOnly]

    def _refresh_stats(self, course_id: int) -> None:
        transaction.on_commit(
            lambda: recalculate_course_enrollment_stats.delay(course_id)
        )

    def perform_create(self, serializer):
        schedule = serializer.save()
        self._refresh_stats(schedule.course_id)

    def perform_update(self, serializer):
        previous_course_id = serializer.instance.course_id
        schedule = serializer.save()
        self._refresh_stats(schedule.course_id)
        if schedule.course_id != previous_course_id:
            self._refresh_stats(previous_course_id)

    def perform_destroy(self, instance):
        course_id = instance.course_id
        instance.delete()
        self._refresh_stats(course_id)


class EnrollmentViewSet(ReadWriteSerializerMixin, viewsets.ModelViewSet):
    serializer_class = EnrollmentWriteSerializer
    read_serializer_class = EnrollmentReadSerializer
    write_serializer_class = EnrollmentWriteSerializer
    filterset_fields = ("student", "course", "status")
    permission_classes = [IsAuthenticated, CanCreateOrModifyEnrollment]

    def get_queryset(self):
        user = self.request.user
        qs = Enrollment.objects.select_related(
            "student",
            "course",
        ).order_by("id")
        if user.is_staff or user.is_superuser:
            return qs
        return qs.filter(student=user)

    def perform_create(self, serializer):
        enrollment = serializer.save()
        transaction.on_commit(
            lambda: recalculate_course_enrollment_stats.delay(enrollment.course_id)
        )

    def perform_update(self, serializer):
        previous_status = serializer.instance.status
        previous_course_id = serializer.instance.course_id
        enrollment = serializer.save()

        if enrollment.status != previous_status:
            prev_status = previous_status
            enrollment_id = enrollment.id
            transaction.on_commit(
                lambda: process_enrollment_status_change.delay(enrollment_id, prev_status)
            )

        transaction.on_commit(
            lambda: recalculate_course_enrollment_stats.delay(enrollment.course_id)
        )
        if enrollment.course_id != previous_course_id:
            transaction.on_commit(
                lambda: recalculate_course_enrollment_stats.delay(previous_course_id)
            )

    def perform_destroy(self, instance):
        course_id = instance.course_id
        instance.delete()
        transaction.on_commit(
            lambda: recalculate_course_enrollment_stats.delay(course_id)
        )