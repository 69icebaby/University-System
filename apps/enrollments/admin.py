from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import Group, Enrollment, Schedule


@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'specialty')
    search_fields = ('name', 'specialty')


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'student', 'course', 'status', 'enrolled_at')
    list_editable = ('status',)
    list_filter = ('status', 'course', 'enrolled_at')
    list_select_related = ('student', 'course')
    search_fields = (
        'student__username',
        'student__first_name',
        'student__last_name',
        'student__email',
        'course__title',
    )
    readonly_fields = ('enrolled_at',)
    ordering = ('-enrolled_at', '-id')
    fieldsets = (
        (
            _('Enrollment details'),
            {
                'fields': ('student', 'course'),
            },
        ),
        (
            _('Status and dates'),
            {
                'fields': ('status', 'enrolled_at'),
            },
        ),
    )


@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ('course', 'day_of_week', 'start_time', 'end_time', 'classroom')
    list_filter = ('day_of_week',)
    search_fields = ('course__title', 'classroom')
    list_select_related = ('course',)
