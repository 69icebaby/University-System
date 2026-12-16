from rest_framework.routers import DefaultRouter

from apps.assignments.api.views import (
    AssignmentViewSet,
    SubmissionViewSet,
    SubmissionFileViewSet,
    GradeViewSet,
)

app_name = "assignments"

router = DefaultRouter()
router.register("submissions", SubmissionViewSet, basename="submission")
router.register("submission-files", SubmissionFileViewSet, basename="submission-file")
router.register("grades", GradeViewSet, basename="grade")
router.register("", AssignmentViewSet, basename="assignment")

urlpatterns = router.urls