from rest_framework import serializers
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _
from typing import Any
from django.utils import timezone

from apps.accounts.models import User

from .models import CourseCategory, Course, CourseMaterial


class TranslationMixin:

    translation_fields = ()

    def to_representation(
        self,
        instance: Course | CourseCategory | CourseMaterial,
    ) -> dict[str, Any]:
        data = super().to_representation(instance)

        language = (get_language() or "en").split("-")[0]

        if language == "kz":
            language = "kk"

        if language in ["ru", "kk"]:
            for field in self.translation_fields:
                translated = getattr(
                    instance,
                    f"{field}_{language}",
                    "",
                )

                if translated:
                    data[field] = translated

        return data


class CourseCategoryWriteSerializer(
    TranslationMixin,
    serializers.ModelSerializer,
):

    translation_fields = ("name", "description")

    class Meta:
        model = CourseCategory
        fields = "__all__"


class CourseCategoryReadSerializer(CourseCategoryWriteSerializer):
    pass


class CourseCategorySerializer(CourseCategoryWriteSerializer):
    pass


class UserSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "first_name", "last_name")


class CourseCategorySummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = CourseCategory
        fields = ("id", "name")


class CourseWriteSerializer(
    TranslationMixin,
    serializers.ModelSerializer,
):

    translation_fields = ("title", "description")

    status_display = serializers.CharField(
        source="get_status_display", read_only=True
    )

    students_count = serializers.IntegerField(read_only=True)
    materials_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Course
        fields = "__all__"
        read_only_fields = ("teacher", "created_at")

    def validate_credits(self, value: int) -> int:
        if value < 1:
            raise serializers.ValidationError(
                _("Credits must be greater than zero.")
            )

        return value

    def validate(
        self, attrs: dict[str, Any]
    ) -> dict[str, Any]:
        status = attrs.get(
            "status",
            getattr(self.instance, "status", Course.Status.ACTIVE),
        )

        end_date = attrs.get(
            "end_date",
            getattr(self.instance, "end_date", None),
        )

        if (
            status == Course.Status.ACTIVE
            and end_date
            and end_date < timezone.localdate()
        ):
            raise serializers.ValidationError({
                "end_date": _("Course has already ended."),
            })

        return attrs


class CourseReadSerializer(CourseWriteSerializer):
    status_display = serializers.CharField(
        source="get_status_display", read_only=True
    )
    teacher = UserSummarySerializer(read_only=True)
    category = CourseCategorySummarySerializer(read_only=True)


class CourseSerializer(CourseWriteSerializer):
    def validate(
        self, attrs: dict[str, Any]
    ) -> dict[str, Any]:
        status = attrs.get(
            "status",
            getattr(self.instance, "status", Course.Status.ACTIVE),
        )

        end_date = attrs.get(
            "end_date",
            getattr(self.instance, "end_date", None),
        )

        if (
            status == Course.Status.ACTIVE
            and end_date
            and end_date < timezone.localdate()
        ):
            raise serializers.ValidationError({
                "end_date": _("Course has already ended."),
            })

        return attrs



class CourseMaterialWriteSerializer(
    TranslationMixin,
    serializers.ModelSerializer,
):

    translation_fields = ("title", "description")

    class Meta:
        model = CourseMaterial
        fields = "__all__"
        read_only_fields = ("created_at",)

    def validate_course(self, course: Course) -> Course:
        user = self.context["request"].user

        if (
            user.role != "admin"
            and not user.is_superuser
            and course.teacher_id != user.id
        ):
            raise serializers.ValidationError(
                _("You cannot manage materials of this course.")
            )

        return course


class CourseMaterialReadSerializer(CourseMaterialWriteSerializer):
    course = CourseReadSerializer(read_only=True)


class CourseMaterialSerializer(CourseMaterialWriteSerializer):
    pass


