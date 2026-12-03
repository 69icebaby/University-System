
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    courses_home,
    CourseCategoryViewSet,
    CourseViewSet,
    CourseMaterialViewSet,
)

app_name = "courses"

router = DefaultRouter()
router.register(
    "categories", 
    CourseCategoryViewSet, 
    basename="category"
)
router.register(
    "courses", 
    CourseViewSet, 
    basename="course"
)
router.register(
    "materials", 
    CourseMaterialViewSet, 
    basename="material"
)

urlpatterns = [
    path("", courses_home, name="home"),
    path("", include(router.urls)),
]
