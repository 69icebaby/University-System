from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from apps.accounts.models import StudentProfile, TeacherProfile, User
from apps.courses.models import Course

from apps.assignments.models import (
    Assignment,
    Submission,
    SubmissionFile,
    Grade,
)

class CourseSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = ("id", "code", "title")

class UserSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "first_name", "last_name")

class StudentProfileSummarySerializer(serializers.ModelSerializer):
    user = UserSummarySerializer(read_only=True)

    class Meta:
        model = StudentProfile
        fields = ("id", "student_id", "user")

class AssignmentSummarySerializer(serializers.ModelSerializer):
    course = CourseSummarySerializer(read_only=True)

    class Meta:
        model = Assignment
        fields = ("id", "title", "course", "due_date", "max_score")

class TeacherProfileSummarySerializer(serializers.ModelSerializer):
    user = UserSummarySerializer(read_only=True)

    class Meta:
        model = TeacherProfile
        fields = ("id", "user", "department", "position")

class SubmissionSummarySerializer(serializers.ModelSerializer):
    assignment = AssignmentSummarySerializer(read_only=True)
    student = StudentProfileSummarySerializer(read_only=True)

    class Meta:
        model = Submission
        fields = ("id", "assignment", "student", "status", "submitted_at")


class AssignmentWriteSerializer(serializers.ModelSerializer):
    def validate(self, attrs):
        if (
            self.instance
            and "course" in attrs
            and attrs["course"] != self.instance.course
        ):
            raise serializers.ValidationError({
                "course": _("You cannot move an assignment to another course.")
            })

        return attrs

    class Meta:
        model = Assignment
        fields = "__all__"
        read_only_fields = ["id", "created_at", "updated_at"]

class SubmissionWriteSerializer(serializers.ModelSerializer):
    def validate(self, attrs):
        if (
            self.instance
            and "assignment" in attrs
            and attrs["assignment"] != self.instance.assignment
        ):
            raise serializers.ValidationError({
                "assignment": _("You cannot move a submission to another assignment.")
            })

        return attrs

    class Meta:
        model = Submission
        fields = "__all__"
        read_only_fields = [
            "id",
            "student",
            "submitted_at",
            "status",
        ]

class SubmissionFileWriteSerializer(serializers.ModelSerializer):
    def validate(self, attrs):
        if (
            self.instance
            and "submission" in attrs
            and attrs["submission"] != self.instance.submission
        ):
            raise serializers.ValidationError({
                "submission": _("You cannot move a file to another submission.")
            })

        return attrs

    class Meta:
        model = SubmissionFile
        fields = "__all__"
        read_only_fields = ["id", "uploaded_at"]

class GradeWriteSerializer(serializers.ModelSerializer):
    def validate(self, attrs):
        if (
            self.instance
            and "submission" in attrs
            and attrs["submission"] != self.instance.submission
        ):
            raise serializers.ValidationError({
                "submission": _("You cannot move a grade to another submission.")
            })

        submission = attrs.get(
            "submission",
            self.instance.submission if self.instance else None,
        )
        score = attrs.get(
            "score",
            self.instance.score if self.instance else None,
        )

        if submission and score is not None:
            if score > submission.assignment.max_score:
                raise serializers.ValidationError({
                    "score": _("Score cannot exceed the assignment's maximum score.")
                })

        return attrs

    class Meta:
        model = Grade
        fields = "__all__"
        read_only_fields = ["id", "graded_by", "graded_at"]


class AssignmentReadSerializer(serializers.ModelSerializer):
    course = CourseSummarySerializer(read_only=True)

    class Meta:
        model = Assignment
        fields = "__all__"

class SubmissionReadSerializer(serializers.ModelSerializer):
    assignment = AssignmentSummarySerializer(read_only=True)
    student = StudentProfileSummarySerializer(read_only=True)

    class Meta:
        model = Submission
        fields = "__all__"

class SubmissionFileReadSerializer(serializers.ModelSerializer):
    submission = SubmissionSummarySerializer(read_only=True)

    class Meta:
        model = SubmissionFile
        fields = "__all__"

class GradeReadSerializer(serializers.ModelSerializer):
    submission = SubmissionSummarySerializer(read_only=True)
    graded_by = TeacherProfileSummarySerializer(read_only=True)

    class Meta:
        model = Grade
        fields = "__all__"
