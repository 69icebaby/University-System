from rest_framework import serializers
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User

from .models import CourseCategory, Course, CourseMaterial


class TranslationMixin:

    translation_fields = ()

    def to_representation(self, instance):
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

    class Meta:
        model = Course
        fields = "__all__"
        read_only_fields = ("teacher", "created_at")

    def validate_credits(self, value):
        if value < 1:
            raise serializers.ValidationError(
                _("Credits must be greater than zero.")
            )

        return value


class CourseReadSerializer(CourseWriteSerializer):
    status_display = serializers.CharField(
        source="get_status_display", read_only=True
    )
    teacher = UserSummarySerializer(read_only=True)
    category = CourseCategorySummarySerializer(read_only=True)


class CourseSerializer(CourseWriteSerializer):
    pass


class CourseMaterialWriteSerializer(
    TranslationMixin,
    serializers.ModelSerializer,
):

    translation_fields = ("title", "description")

    class Meta:
        model = CourseMaterial
        fields = "__all__"
        read_only_fields = ("created_at",)

    def validate_course(self, course):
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


