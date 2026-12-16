from django.db import transaction
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from .models import Enrollment, Group, Schedule
from .permissions import CanCreateOrModifyEnrollment, IsStaffOrReadOnly
from .serializers import EnrollmentSerializer, GroupSerializer, ScheduleSerializer
from .tasks import process_enrollment_status_change, recalculate_course_enrollment_stats


class GroupViewSet(viewsets.ModelViewSet):
    queryset = Group.objects.all()
    serializer_class = GroupSerializer
    permission_classes = [IsStaffOrReadOnly]


class ScheduleViewSet(viewsets.ModelViewSet):
    queryset = Schedule.objects.select_related("course").all()
    serializer_class = ScheduleSerializer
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


class EnrollmentViewSet(viewsets.ModelViewSet):
    queryset = Enrollment.objects.all()
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated, CanCreateOrModifyEnrollment]

    def get_queryset(self):
        user = self.request.user
        qs = Enrollment.objects.select_related("student", "course")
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