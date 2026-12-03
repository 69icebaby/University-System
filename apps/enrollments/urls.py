from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import EnrollmentViewSet, GroupViewSet, ScheduleViewSet

router = DefaultRouter()
router.register(r"groups", GroupViewSet, basename="group")
router.register(r"schedules", ScheduleViewSet, basename="schedule")
router.register(r"enrollments", EnrollmentViewSet, basename="enrollment")

urlpatterns = [
    path("", include(router.urls)),
]