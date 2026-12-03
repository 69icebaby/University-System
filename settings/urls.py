from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

urlpatterns = [
    path("api/accounts/", include("apps.accounts.urls")),
    path("admin/", admin.site.urls),

    path("api/", include("apps.courses.urls")),
    path("api/enrollments/", include("apps.enrollments.urls")),
    path("api/notifications/", include("apps.notifications.urls")),
    path("api/assignments/", include("apps.assignments.api.urls")),

    path("api-auth/", include("rest_framework.urls")),

    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path(
        "api/redoc/",
        SpectacularRedocView.as_view(url_name="schema"),
        name="redoc",
    ),
]