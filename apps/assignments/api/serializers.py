from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from apps.assignments.models import (
    Assignment,
    Submission,
    SubmissionFile,
    Grade,
)


class AssignmentSerializer(serializers.ModelSerializer):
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


class SubmissionSerializer(serializers.ModelSerializer):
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


class SubmissionFileSerializer(serializers.ModelSerializer):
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


class GradeSerializer(serializers.ModelSerializer):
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
