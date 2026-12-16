from datetime import time
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.courses.models import Course

from .models import Enrollment, Group, Schedule
from .tasks import (
    expire_stale_pending_enrollments,
    process_enrollment_status_change,
    recalculate_course_enrollment_stats,
)

User = get_user_model()


class EnrollmentsModuleTests(APITestCase):
    def setUp(self):
        self.student = self._create_user("student1", is_staff=False)
        self.other_student = self._create_user("student2", is_staff=False)
        self.staff_user = self._create_user("staff1", is_staff=True)
        self.teacher = self._create_user("teacher1", is_staff=True)

        self.course = Course.objects.create(
            teacher=self.teacher,
            code="CS101",
            title="Introduction to Django",
            credits=5,
        )
        self.second_course = Course.objects.create(
            teacher=self.teacher,
            code="CS102",
            title="Celery & Redis",
            credits=4,
        )

        self.group = Group.objects.create(
            name="CS-21",
            specialty="Computer Science",
        )
        self.schedule = Schedule.objects.create(
            course=self.course,
            day_of_week=Schedule.DayOfWeek.MONDAY,
            start_time=time(10, 0),
            end_time=time(11, 30),
            classroom="101A",
        )
        self.enrollment = Enrollment.objects.create(
            student=self.student,
            course=self.course,
            status=Enrollment.Status.PENDING,
        )

    def _create_user(self, username: str, is_staff: bool = False):
        kwargs = {
            "username": username,
            "password": "Password123!",
            "is_staff": is_staff,
        }
        if any(f.name == "email" for f in User._meta.fields):
            field = User._meta.get_field("email")
            if not field.blank and not field.null:
                kwargs["email"] = f"{username}@example.com"
        return User.objects.create_user(**kwargs)

    # --- 1. CRUD ---

    def test_group_crud_lifecycle(self):
        self.client.force_authenticate(user=self.staff_user)
        list_url = reverse("group-list")

        create_res = self.client.post(
            list_url,
            {"name": "CS-22", "specialty": "Artificial Intelligence"},
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        group_id = create_res.data["id"]

        list_res = self.client.get(list_url)
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        self.assertTrue(
            any(item["id"] == group_id for item in list_res.data["results"])
        )

        detail_url = reverse("group-detail", args=[group_id])
        patch_res = self.client.patch(
            detail_url,
            {"specialty": "Applied AI"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["specialty"], "Applied AI")

        del_res = self.client.delete(detail_url)
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Group.objects.filter(pk=group_id).exists())

    def test_schedule_crud_and_time_validation(self):
        self.client.force_authenticate(user=self.staff_user)
        list_url = reverse("schedule-list")

        bad_res = self.client.post(
            list_url,
            {
                "course": self.course.id,
                "day_of_week": Schedule.DayOfWeek.TUESDAY,
                "start_time": "14:00:00",
                "end_time": "13:00:00",
                "classroom": "202B",
            },
            format="json",
        )
        self.assertEqual(bad_res.status_code, status.HTTP_400_BAD_REQUEST)

        create_res = self.client.post(
            list_url,
            {
                "course": self.course.id,
                "day_of_week": Schedule.DayOfWeek.TUESDAY,
                "start_time": "14:00:00",
                "end_time": "15:30:00",
                "classroom": "202B",
            },
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        schedule_id = create_res.data["id"]

        detail_url = reverse("schedule-detail", args=[schedule_id])
        patch_res = self.client.patch(
            detail_url,
            {"classroom": "303C"},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_res.data["classroom"], "303C")

        del_res = self.client.delete(detail_url)
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Schedule.objects.filter(pk=schedule_id).exists())

    def test_enrollment_create_and_duplicate_rejected(self):
        self.client.force_authenticate(user=self.student)
        list_url = reverse("enrollment-list")

        create_res = self.client.post(
            list_url,
            {"course": self.second_course.id},
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create_res.data["status"], Enrollment.Status.PENDING)
        self.assertEqual(create_res.data["student"], self.student.id)

        dup_res = self.client.post(
            list_url,
            {"course": self.second_course.id},
            format="json",
        )
        self.assertEqual(dup_res.status_code, status.HTTP_400_BAD_REQUEST)

    # --- 2. Enrollment Status Transitions ---

    def test_student_cannot_set_or_change_status(self):
        self.client.force_authenticate(user=self.student)
        list_url = reverse("enrollment-list")

        create_res = self.client.post(
            list_url,
            {
                "course": self.second_course.id,
                "status": Enrollment.Status.APPROVED,
            },
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create_res.data["status"], Enrollment.Status.PENDING)

        detail_url = reverse("enrollment-detail", args=[self.enrollment.id])
        patch_res = self.client.patch(
            detail_url,
            {"status": Enrollment.Status.APPROVED},
            format="json",
        )
        self.assertEqual(patch_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.status, Enrollment.Status.PENDING)

    def test_staff_status_transitions_approved_and_rejected(self):
        self.client.force_authenticate(user=self.staff_user)
        detail_url = reverse("enrollment-detail", args=[self.enrollment.id])

        approve_res = self.client.patch(
            detail_url,
            {"status": Enrollment.Status.APPROVED},
            format="json",
        )
        self.assertEqual(approve_res.status_code, status.HTTP_200_OK)
        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.status, Enrollment.Status.APPROVED)

        reject_res = self.client.patch(
            detail_url,
            {"status": Enrollment.Status.REJECTED},
            format="json",
        )
        self.assertEqual(reject_res.status_code, status.HTTP_200_OK)
        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.status, Enrollment.Status.REJECTED)

    # --- 3. Permissions ---

    def test_anonymous_user_denied_on_endpoints(self):
        for url in [
            reverse("group-list"),
            reverse("schedule-list"),
            reverse("enrollment-list"),
        ]:
            res = self.client.get(url)
            self.assertIn(
                res.status_code,
                (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
            )

    def test_student_cannot_write_groups_or_schedules(self):
        self.client.force_authenticate(user=self.student)

        group_res = self.client.post(
            reverse("group-list"),
            {"name": "CS-99", "specialty": "Test"},
            format="json",
        )
        self.assertIn(
            group_res.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )

        schedule_res = self.client.post(
            reverse("schedule-list"),
            {
                "course": self.course.id,
                "day_of_week": Schedule.DayOfWeek.WEDNESDAY,
                "start_time": "09:00:00",
                "end_time": "10:00:00",
                "classroom": "105",
            },
            format="json",
        )
        self.assertIn(
            schedule_res.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )

    def test_enrollment_object_permissions_for_other_student_and_staff(self):
        other_enrollment = Enrollment.objects.create(
            student=self.other_student,
            course=self.second_course,
            status=Enrollment.Status.PENDING,
        )
        other_detail_url = reverse("enrollment-detail", args=[other_enrollment.id])

        self.client.force_authenticate(user=self.student)
        list_res = self.client.get(reverse("enrollment-list"))
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        returned_ids = [row["id"] for row in list_res.data["results"]]
        self.assertIn(self.enrollment.id, returned_ids)
        self.assertNotIn(other_enrollment.id, returned_ids)

        detail_res = self.client.get(other_detail_url)
        self.assertIn(
            detail_res.status_code,
            (status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND),
        )

        self.client.force_authenticate(user=self.staff_user)
        staff_res = self.client.get(other_detail_url)
        self.assertEqual(staff_res.status_code, status.HTTP_200_OK)

    # --- 4. Celery Tasks ---

    def test_celery_tasks_triggered_and_executable(self):
        self.client.force_authenticate(user=self.staff_user)
        detail_url = reverse("enrollment-detail", args=[self.enrollment.id])

        with patch("apps.enrollments.views.recalculate_course_enrollment_stats.delay"):
            with patch("apps.enrollments.views.process_enrollment_status_change.delay") as mock_status_task:
                with self.captureOnCommitCallbacks(execute=True):
                    res = self.client.patch(
                        detail_url,
                        {"status": Enrollment.Status.APPROVED},
                        format="json",
                    )
                    self.assertEqual(res.status_code, status.HTTP_200_OK)

                mock_status_task.assert_called_once_with(
                    self.enrollment.id,
                    Enrollment.Status.PENDING,
                )

        with override_settings(CELERY_TASK_ALWAYS_EAGER=True):
            stats_result = recalculate_course_enrollment_stats.apply(args=[self.course.id])
            self.assertTrue(stats_result.successful())

            status_result = process_enrollment_status_change.apply(
                args=[self.enrollment.id, Enrollment.Status.PENDING]
            )
            self.assertTrue(status_result.successful())

            expire_result = expire_stale_pending_enrollments.apply()
            self.assertTrue(expire_result.successful())
