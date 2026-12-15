from django.utils.translation import gettext_lazy as _
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied

from settings.api import ReadWriteSerializerMixin

from apps.enrollments.models import Enrollment
from apps.assignments.models import (
    Assignment,
    Submission,
    SubmissionFile,
    Grade,
)
from apps.assignments.api.pagination import AssignmentPagination
from apps.assignments.api.serializers import (
    AssignmentReadSerializer,
    AssignmentWriteSerializer,
    GradeReadSerializer,
    GradeWriteSerializer,
    SubmissionFileReadSerializer,
    SubmissionFileWriteSerializer,
    SubmissionReadSerializer,
    SubmissionWriteSerializer,
)

from apps.assignments.api.permissions import (
    AssignmentPermission,
    IsSubmissionOwnerOrTeacher,
    GradePermission,
)

from apps.assignments.tasks import notify_student_graded


class AssignmentViewSet(ReadWriteSerializerMixin, viewsets.ModelViewSet):
    queryset = Assignment.objects.select_related("course").all()
    serializer_class = AssignmentWriteSerializer
    read_serializer_class = AssignmentReadSerializer
    write_serializer_class = AssignmentWriteSerializer
    filterset_fields = ("course", "due_date", "max_score")
    pagination_class = AssignmentPagination
    permission_classes = [IsAuthenticated, AssignmentPermission]

    def perform_create(self, serializer):
        course = serializer.validated_data["course"]

        if (
            self.request.user.role == "teacher"
            and course.teacher_id != self.request.user.id
        ):
            raise PermissionDenied(_("You cannot create assignments for this course."))

        serializer.save()

    def get_queryset(self):
        user = self.request.user

        if user.role == "admin":
            return self.queryset

        if user.role == "teacher":
            return self.queryset.filter(course__teacher=user)

        return self.queryset.filter(
            course__enrollments__student=user,
            course__enrollments__status=Enrollment.Status.APPROVED,
        ).distinct()


class SubmissionViewSet(ReadWriteSerializerMixin, viewsets.ModelViewSet):
    queryset = Submission.objects.select_related(
        "assignment__course",
        "student__user",
    ).all()
    serializer_class = SubmissionWriteSerializer
    read_serializer_class = SubmissionReadSerializer
    write_serializer_class = SubmissionWriteSerializer
    filterset_fields = ("assignment", "student", "status")
    pagination_class = AssignmentPagination
    permission_classes = [IsAuthenticated, IsSubmissionOwnerOrTeacher]

    def perform_create(self, serializer):
        user = self.request.user

        if user.role != "student":
            raise PermissionDenied(_("Only students can submit assignments."))

        assignment = serializer.validated_data["assignment"]

        if not Enrollment.objects.filter(
            student=user,
            course=assignment.course,
            status=Enrollment.Status.APPROVED,
        ).exists():
            raise PermissionDenied(_("You are not enrolled in this course."))

        serializer.save(student=user.student_profile)

    def get_queryset(self):
        user = self.request.user

        if user.role == "admin":
            return self.queryset

        if user.role == "teacher":
            return self.queryset.filter(
                assignment__course__teacher=user
            )

        return self.queryset.filter(student__user=user)


class SubmissionFileViewSet(ReadWriteSerializerMixin, viewsets.ModelViewSet):
    queryset = SubmissionFile.objects.select_related(
        "submission__student__user",
        "submission__assignment__course",
    ).all()
    serializer_class = SubmissionFileWriteSerializer
    read_serializer_class = SubmissionFileReadSerializer
    write_serializer_class = SubmissionFileWriteSerializer
    filterset_fields = ("submission", "filename")
    pagination_class = AssignmentPagination
    permission_classes = [IsAuthenticated, IsSubmissionOwnerOrTeacher]

    def perform_create(self, serializer):
        user = self.request.user
        submission = serializer.validated_data["submission"]

        if user.role != "student":
            raise PermissionDenied(_("Only students can upload submission files."))

        if submission.student.user_id != user.id:
            raise PermissionDenied(_("You cannot upload files to another student's submission."))

        serializer.save()

    def get_queryset(self):
        user = self.request.user

        if user.role == "admin":
            return self.queryset

        if user.role == "teacher":
            return self.queryset.filter(
                submission__assignment__course__teacher=user
            )

        return self.queryset.filter(submission__student__user=user)


class GradeViewSet(ReadWriteSerializerMixin, viewsets.ModelViewSet):
    queryset = Grade.objects.select_related(
        "submission__assignment__course",
        "submission__student__user",
        "graded_by__user",
    ).all()
    serializer_class = GradeWriteSerializer
    read_serializer_class = GradeReadSerializer
    write_serializer_class = GradeWriteSerializer
    filterset_fields = ("submission", "graded_by", "score")
    pagination_class = AssignmentPagination
    permission_classes = [IsAuthenticated, GradePermission]

    def perform_create(self, serializer):
        if self.request.user.role != "teacher":
            raise PermissionDenied(_("Only teachers can grade submissions."))

        grade = serializer.save(
            graded_by=self.request.user.teacher_profile
        )

        notify_student_graded.delay(grade.id)

    def get_queryset(self):
        user = self.request.user

        if user.role == "admin":
            return self.queryset

        if user.role == "teacher":
            return self.queryset.filter(
                submission__assignment__course__teacher=user
            )

        return self.queryset.filter(submission__student__user=user)
