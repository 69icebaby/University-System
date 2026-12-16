
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from apps.accounts.models import User
from apps.courses.models import Course

from .models import Enrollment, Group, Schedule


# Summary serializers

class CourseSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = ("id", "code", "title")


class UserSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "first_name", "last_name")


# Write serializers

class GroupWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = ["id", "name", "specialty"]


class ScheduleWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Schedule
        fields = ["id", "course", "day_of_week", "start_time", "end_time", "classroom"]

    def validate(self, attrs):
        start_time = attrs.get("start_time", getattr(self.instance, "start_time", None))
        end_time = attrs.get("end_time", getattr(self.instance, "end_time", None))

        if start_time and end_time and end_time <= start_time:
            raise serializers.ValidationError(
                {"end_time": _("End time must be later than start time.")}
            )

        return attrs


class EnrollmentWriteSerializer(serializers.ModelSerializer):
    student = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Enrollment
        fields = ["id", "student", "course", "status", "enrolled_at"]
        read_only_fields = ["id", "student", "enrolled_at"]

    def validate(self, attrs):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        is_staff_user = bool(
            user and user.is_authenticated and (user.is_staff or user.is_superuser)
        )

        if not is_staff_user and "status" in attrs:
            if self.instance is None:
                attrs["status"] = Enrollment.Status.PENDING
            elif attrs["status"] != self.instance.status:
                raise serializers.ValidationError(
                    {"status": _("Only staff can change enrollment status.")}
                )

        course = attrs.get("course", getattr(self.instance, "course", None))
        student = self.instance.student if self.instance else user

        if student and student.is_authenticated and course:
            qs = Enrollment.objects.filter(student=student, course=course)

            if self.instance is not None:
                qs = qs.exclude(pk=self.instance.pk)

            if qs.exists():
                raise serializers.ValidationError(
                    {"non_field_errors": [_("Enrollment for this course already exists.")]}
                )

        return attrs

    def create(self, validated_data):
        request = self.context.get("request")
        user = getattr(request, "user", None)

        if user and user.is_authenticated:
            validated_data["student"] = user

        if not (user and user.is_authenticated and (user.is_staff or user.is_superuser)):
            validated_data["status"] = Enrollment.Status.PENDING

        return super().create(validated_data)


# Read serializers

class GroupReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = ["id", "name", "specialty"]
        read_only_fields = ["id"]


class ScheduleReadSerializer(serializers.ModelSerializer):
    course = CourseSummarySerializer(read_only=True)

    class Meta:
        model = Schedule
        fields = ["id", "course", "day_of_week", "start_time", "end_time", "classroom"]


class EnrollmentReadSerializer(serializers.ModelSerializer):
    student = UserSummarySerializer(read_only=True)
    course = CourseSummarySerializer(read_only=True)

    class Meta:
        model = Enrollment
        fields = ["id", "student", "course", "status", "enrolled_at"]
