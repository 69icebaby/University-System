from django.contrib import admin
from unfold.admin import ModelAdmin, StackedInline, TabularInline
from .models import Assignment, Grade, Submission, SubmissionFile


class SubmissionFileInline(TabularInline):
    model = SubmissionFile
    extra = 0
    readonly_fields = ("uploaded_at",)

class GradeInline(StackedInline):
    model = Grade
    extra = 0 
    max_num = 1
    readonly_fields = ("graded_at", )

@admin.register(Assignment)
class AssignmentAdmin(ModelAdmin):
    list_per_page = 10
    list_display = (
        "title",
        "course",
        "due_date",
        "max_score",
        "created_at",
    )
    list_filter = ("course", "due_date",)
    search_fields = (
        "title",
        "description",
        "course__title",
        "course__code",
    )
    list_select_related = ("course",)
    readonly_fields = ("created_at", "updated_at",)
    date_hierarchy = "due_date"

@admin.register(Submission)
class SubmissionAdmin(ModelAdmin):
    list_per_page = 10
    list_display = (
        "id",
        "assignment",
        "student",
        "status",
        "submitted_at",
    )
    list_filter = ("status", "assignment")
    search_fields = (
        "assignment__title",
        "student__user__username",
        "student__student_id",
    )
    list_select_related = ("assignment", "student__user",)
    readonly_fields = ("submitted_at",)
    inlines = (SubmissionFileInline, GradeInline)

@admin.register(SubmissionFile)
class SubmissionFileAdmin(ModelAdmin):
    list_per_page = 10
    list_display = (
        "filename",
        "submission",
        "uploaded_at",
    )
    search_fields = (
        "filename",
        "submission__assignment__title",
    )
    list_select_related = ("submission", "submission__assignment",)
    readonly_fields = ("uploaded_at", )

@admin.register(Grade)
class GradeAdmin(ModelAdmin):
    list_per_page = 10
    list_display = (
        "submission",
        "score",
        "graded_by",
        "graded_at",
    )
    list_filter = ("graded_at", )
    search_fields = (
        "submission__assignment__title",
        "submission__student__user__username",
        "graded_by__user__username",
    )
    list_select_related = (
        "submission__assignment",
        "submission__student__user",
        "graded_by__user",
    )
    readonly_fields = ("graded_at", )