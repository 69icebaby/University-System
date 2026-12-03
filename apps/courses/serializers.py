from rest_framework import serializers
from .models import CourseCategory, Course, CourseMaterial

class CourseCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = CourseCategory
        fields = "__all__"

class CourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = "__all__"
        read_only_fields = ("teacher",  "created_at")

    def validate_credits(self, value):
        if value < 1:
            raise serializers.ValidationError(
                "Credits must be greater than zero."
            )
        return value

class CourseMaterialSerializer(serializers.ModelSerializer):
    class Meta:
        model = CourseMaterial
        fields = "__all__"
        read_only_fields = ("created_at",)

    def validate_course(self, course):
        user = self.context["request"].user

        if(
            user.role != "admin"
            and not user.is_superuser
            and course.teacher_id != user.id
        ):
            raise serializers.ValidationError(
                "You cannot manage materials of this course."
            )
        return course