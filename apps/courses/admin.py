import csv

from django.db.models import QuerySet
from django.contrib import admin
from django.http import HttpResponse, HttpRequest
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin

from .models import Course, CourseCategory, CourseMaterial


@admin.register(CourseCategory)
class CourseCategoryAdmin(ModelAdmin):
    list_display = ("id", "name", "name_ru", "name_kk")
    search_fields = ("name", "name_ru", "name_kk")
    ordering = ("name",)
    list_per_page = 20

    fieldsets = (
        (_("General information"), {
            "fields": ("name", "description"),
        }),
        (_("Russian translation"), {
            "fields": ("name_ru", "description_ru"),
        }),
        (_("Kazakh translation"), {
            "fields": ("name_kk", "description_kk"),
        }),
    )


@admin.register(Course)
class CourseAdmin(ModelAdmin):
    list_display = (
        "id",
        "code",
        "title",
        "teacher",
        "category",
        "credits",
        "semester",
        "status",
        "end_date",
        "created_at",
    )

    list_display_links = ("code", "title")
    list_filter = (
        "status",
        "category",
        "semester",
        "teacher",
        "created_at",
        "end_date",
    )
    search_fields = (
        "code",
        "title",
        "title_ru",
        "title_kk",
        "teacher__username",
        "teacher__first_name",
        "teacher__last_name",
        "category__name",

    )

    ordering = ("code",)
    list_select_related = ("teacher", "category")
    readonly_fields = ("created_at",)
    list_per_page = 20
    date_hierarchy = "created_at"
    autocomplete_fields = ("teacher", "category")
    actions = ("export_courses_csv",)

    fieldsets = (
        (_("General information"), {
            "fields": ("code", "title", "description"),
        }),
        (_("Course details"), {
            "fields": (
                "teacher",
                "category",
                "credits",
                "semester",
                "status",
            ),
        }),
        (_("Russian translation"), {
            "fields": ("title_ru", "description_ru"),
        }),
        (_("Kazakh translation"), {
            "fields": ("title_kk", "description_kk"),
        }),
        (_("Dates"), {
            "fields": ("end_date", "created_at"),
        }),
    )

    @admin.action(
        description=("Export selected courses to CSV"),
        permissions=["view"],
    )
    def export_courses_csv(
        self,
        request: HttpRequest,
        queryset: QuerySet[Course],
    ) -> HttpResponse:
        response = HttpResponse(
            content_type="text/csv; charset=utf-8",
        )
        response["Content-Disposition"] = (
            'attachment; filename="courses.csv"'
        )
        response.write("\ufeff")

        writer = csv.writer(response)
        writer.writerow([
            "ID",
            "Code",
            "Title",
            "Teacher",
            "Category",
            "Credits",
            "Semester",
            "Status",
            "End date",
            "Created at",
        ])
        queryset = queryset.select_related(
            "teacher",
            "category",
        )

        for course in queryset:
            writer.writerow([
                course.id,
                course.code,
                course.title,
                course.teacher.username,
                course.category.name if course.category else "",
                course.credits,
                course.semester,
                course.get_status_display(),
                course.end_date or "",
                course.created_at,
            ])

        return response


@admin.register(CourseMaterial)
class CourseMaterialAdmin(ModelAdmin):
    list_display = (
        "id",
        "title",
        "course",
        "material_type",
        "created_at",
    )

    list_display_links = ("title",)
    list_filter = (
        "material_type",
        "course",
        "created_at",
    )
    search_fields = ("title", "title_ru", "title_kk",
                     "course__code", "course__title")
    list_select_related = ("course",)
    ordering = ("-created_at",)
    readonly_fields = ("created_at",)
    autocomplete_fields = ("course",)
    list_per_page = 20
    date_hierarchy = "created_at"

    fieldsets = (
        (_("General information"), {
            "fields": (
                "course",
                "title",
                "description",
                "material_type",
                "file",
            ),
        }),
        (_("Russian translation"), {
            "fields": ("title_ru", "description_ru"),
        }),
        (_("Kazakh translation"), {
            "fields": ("title_kk", "description_kk"),
        }),
        (_("Dates"), {
            "fields": ("created_at",),
        }),
    )
