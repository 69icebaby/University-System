import csv
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.db.models import QuerySet
from django.http import HttpResponse, HttpRequest
from .models import StudentProfile, TeacherProfile, User
from unfold.admin import ModelAdmin


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = (
        "username",
        "email",
        "first_name",
        "last_name",
        "role",
        "preferred_language",
        "is_active",
        "is_staff",
    )

    list_filter = (
        "role",
        "preferred_language",
        "is_active",
        "is_staff",
    )

    search_fields = (
        "username",
        "email",
        "first_name",
        "last_name",
    )

    fieldsets = UserAdmin.fieldsets + (
        (
            "University information",
            {
                "fields": ("role", "preferred_language"),
            },
        ),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            "University information",
            {
                "fields": ("role", "preferred_language"),
            },
        ),
    )

    actions = (
        "activate_users",
        "deactivate_users",
    )

    @admin.action(description="Activate selected users")
    def activate_users(self, request, queryset) -> None:
        queryset.update(is_active=True)

    @admin.action(description="Deactivate selected users")
    def deactivate_users(self, request, queryset) -> None:
        queryset.update(is_active=False)


@admin.register(StudentProfile)
class StudentProfileAdmin(ModelAdmin):
    list_display = (
        "student_id",
        "user",
        "faculty",
        "year_of_study",
    )

    search_fields = (
        "student_id",
        "user__username",
        "user__first_name",
        "user__last_name",
    )

    list_filter = (
        "faculty",
        "year_of_study",
    )
    list_select_related = ("user",)
    actions = ("export_students_csv",)
    @admin.action(
        description="Export selected students to CSV",
        permissions=["view"],
    )
    def export_students_csv(
        self,
        request:HttpRequest,
        queryset:QuerySet[StudentProfile],
    ) -> HttpResponse:
        response = HttpResponse(
            content_type="text/csv; charset=utf-8",

        )
        response["Content-Disposition"] = (
            'attachment; filename="students.csv"'
        )
        response.write("\ufeff")

        writer = csv.writer(response)

        writer.writerow([
            "Student ID",
            "Username",
            "First name",
            "Last name",
            "Email",
            "Faculty",
            "Year of study",
        ])

        for student in queryset.select_related("user"):
            writer.writerow([
                student.student_id,
                student.user.username,
                student.user.first_name,
                student.user.last_name,
                student.user.email,
                student.faculty,
                student.year_of_study,
            ])
        return response


@admin.register(TeacherProfile)
class TeacherProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "department",
        "position",
    )

    search_fields = (
        "user__username",
        "user__first_name",
        "user__last_name",
        "department",
    )

    list_filter = (
        "department",
        "position",
    )
    list_select_related = ("user",)