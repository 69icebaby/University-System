from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from django.utils.translation import override

from rest_framework.test import APIClient

from apps.enrollments.models import Enrollment
from apps.notifications.models import Notification

from .models import Course, CourseCategory, CourseMaterial
from .serializers import CourseReadSerializer
from .tasks import (
    notify_teacher_course_created,
    notify_students_new_material,
    deactivate_expired_courses,
)


User = get_user_model()


class CourseCategoryTest(TestCase):

    def test_category_creation(self):
        category = CourseCategory.objects.create(
            name="Programming",
            description="Programming courses",
        )

        self.assertEqual(category.name, "Programming")
        self.assertEqual(str(category), "Programming")


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        }
    }
)
class CoursesAPITest(TestCase):

    def setUp(self):
        cache.clear()

        self.admin = User.objects.create_user(
            username="test_admin",
            role="admin",
        )

        self.teacher = User.objects.create_user(
            username="test_teacher",
            role="teacher",
        )

        self.other_teacher = User.objects.create_user(
            username="other_teacher",
            role="teacher",
        )

        self.student = User.objects.create_user(
            username="test_student",
            role="student",
        )

        self.category = CourseCategory.objects.create(
            name="Programming",
        )

        self.course = Course.objects.create(
            teacher=self.teacher,
            category=self.category,
            code="CS101",
            title="Python Programming",
            title_ru="Программирование на Python",
            title_kk="Python бағдарламалау",
            credits=5,
            status=Course.Status.ACTIVE,
        )

        self.client = APIClient()

    def tearDown(self):
        cache.clear()

    def test_course_list(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get("/api/courses/")

        self.assertEqual(response.status_code, 200)

    def test_course_detail(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get(
            f"/api/courses/{self.course.id}/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["code"], "CS101")

    @patch("apps.courses.views.notify_teacher_course_created.delay")
    def test_teacher_create_course(self, mock_task):
        self.client.force_authenticate(user=self.teacher)

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                "/api/courses/",
                {
                    "code": "CS102",
                    "title": "Web Development",
                    "credits": 4,
                },
                format="json",
            )

        self.assertEqual(response.status_code, 201)

        self.assertTrue(
            Course.objects.filter(code="CS102").exists()
        )

        mock_task.assert_called_once_with(response.data["id"])

    def test_teacher_update_own_course(self):
        self.client.force_authenticate(user=self.teacher)

        response = self.client.patch(
            f"/api/courses/{self.course.id}/",
            {"credits": 6},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.course.refresh_from_db()

        self.assertEqual(self.course.credits, 6)

    def test_teacher_delete_own_course(self):
        self.client.force_authenticate(user=self.teacher)

        response = self.client.delete(
            f"/api/courses/{self.course.id}/"
        )

        self.assertEqual(response.status_code, 204)

        self.assertFalse(
            Course.objects.filter(pk=self.course.id).exists()
        )

    def test_student_cannot_create_course(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.post(
            "/api/courses/",
            {
                "code": "CS103",
                "title": "Test Course",
                "credits": 3,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_teacher_cannot_update_other_course(self):
        self.client.force_authenticate(user=self.other_teacher)

        response = self.client.patch(
            f"/api/courses/{self.course.id}/",
            {"credits": 10},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_teacher_cannot_delete_other_course(self):
        self.client.force_authenticate(user=self.other_teacher)

        response = self.client.delete(
            f"/api/courses/{self.course.id}/"
        )

        self.assertEqual(response.status_code, 403)

    def test_category_crud(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            "/api/categories/",
            {"name": "Mathematics"},
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        category_id = response.data["id"]
        url = f"/api/categories/{category_id}/"

        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        response = self.client.patch(
            url,
            {"name": "Applied Mathematics"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["name"],
            "Applied Mathematics",
        )

        response = self.client.delete(url)
        self.assertEqual(response.status_code, 204)

    @patch("apps.courses.views.notify_students_new_material.delay")
    def test_material_crud(self, mock_task):
        self.client.force_authenticate(user=self.teacher)

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                "/api/materials/",
                {
                    "course": self.course.id,
                    "title": "Python Lecture",
                },
                format="json",
            )

        self.assertEqual(response.status_code, 201)

        material_id = response.data["id"]
        url = f"/api/materials/{material_id}/"

        mock_task.assert_called_once_with(material_id)

        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        response = self.client.patch(
            url,
            {"title": "Updated Lecture"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["title"],
            "Updated Lecture",
        )

        response = self.client.delete(url)
        self.assertEqual(response.status_code, 204)

    def test_student_my_courses(self):
        Enrollment.objects.create(
            student=self.student,
            course=self.course,
            status=Enrollment.Status.APPROVED,
        )

        other_course = Course.objects.create(
            teacher=self.teacher,
            code="CS104",
            title=self.course.title,
            credits=3,
        )

        Enrollment.objects.create(
            student=self.student,
            course=other_course,
            status=Enrollment.Status.PENDING,
        )

        self.client.force_authenticate(user=self.student)

        response = self.client.get(
            "/api/courses/my-courses/"
        )

        self.assertEqual(response.status_code, 200)

        course_ids = [
            item["id"] for item in response.data
        ]

        self.assertIn(self.course.id, course_ids)
        self.assertNotIn(other_course.id, course_ids)

    def test_course_activation(self):
        self.client.force_authenticate(user=self.teacher)

        response = self.client.post(
            f"/api/courses/{self.course.id}/deactivate/"
        )

        self.assertEqual(response.status_code, 200)

        self.course.refresh_from_db()

        self.assertEqual(
            self.course.status,
            Course.Status.INACTIVE,
        )

        response = self.client.post(
            f"/api/courses/{self.course.id}/activate/"
        )

        self.assertEqual(response.status_code, 200)

        self.course.refresh_from_db()

        self.assertEqual(
            self.course.status,
            Course.Status.ACTIVE,
        )

    def test_cache_hit_and_miss(self):
        self.client.force_authenticate(user=self.student)

        first_response = self.client.get("/api/courses/")
        second_response = self.client.get("/api/courses/")

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)

        self.assertEqual(first_response["X-Cache"], "MISS")
        self.assertEqual(second_response["X-Cache"], "HIT")

    def test_cache_invalidation_after_update(self):
        self.client.force_authenticate(user=self.teacher)

        self.client.get("/api/courses/")

        response = self.client.get("/api/courses/")

        self.assertEqual(response["X-Cache"], "HIT")

        with self.captureOnCommitCallbacks(execute=True):
            self.course.title = "Updated Programming"
            self.course.save(update_fields=["title"])

        response = self.client.get("/api/courses/")

        self.assertEqual(response["X-Cache"], "MISS")

        self.assertContains(
            response,
            "Updated Programming",
        )

    def test_course_translations(self):
        translations = {
            "en": "Python Programming",
            "ru": "Программирование на Python",
            "kk": "Python бағдарламалау",
        }

        for language, expected_title in translations.items():
            with self.subTest(language=language):
                with override(language):
                    data = CourseReadSerializer(self.course).data

                    self.assertEqual(
                        data["title"],
                        expected_title,
                    )

    def test_cannot_activate_expired_course(self) -> None:
        self.course.end_date = (
            timezone.localdate() - timedelta(days=1)
        )
        self.course.status = Course.Status.INACTIVE
        self.course.save()

        self.client.force_authenticate(user=self.teacher)

        response = self.client.patch(
            f"/api/courses/{self.course.id}/",
            {"status": Course.Status.ACTIVE},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        self.course.refresh_from_db()
        self.assertEqual(
            self.course.status,
            Course.Status.INACTIVE,
        )

    def test_course_annotated_fields(self) -> None:
        Enrollment.objects.create(
            student=self.student,
            course=self.course,
            status=Enrollment.Status.APPROVED,
        )

        CourseMaterial.objects.create(
            course=self.course,
            title="Lecture 1",
        )

        CourseMaterial.objects.create(
            course=self.course,
            title="Lecture 2",
        )

        self.client.force_authenticate(user=self.teacher)

        response = self.client.get(
            f"/api/courses/{self.course.id}/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["students_count"], 1)
        self.assertEqual(response.data["materials_count"], 2)

    def test_cache_invalidation_after_enrollment(self) -> None:
        self.client.force_authenticate(user=self.teacher)

        url = "/api/courses/"

        self.client.get(url)
        response = self.client.get(url)

        self.assertEqual(response["X-Cache"], "HIT")

        with self.captureOnCommitCallbacks(execute=True):
            Enrollment.objects.create(
                student=self.student,
                course=self.course,
                status=Enrollment.Status.APPROVED,
            )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["X-Cache"], "MISS")
        self.assertEqual(response.data[0]["students_count"], 1)


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        }
    }
)
class CoursesCeleryTest(TestCase):

    def setUp(self):
        self.teacher = User.objects.create_user(
            username="celery_teacher",
            role="teacher",
        )

        self.student = User.objects.create_user(
            username="celery_student",
            role="student",
        )

        self.course = Course.objects.create(
            teacher=self.teacher,
            code="CEL101",
            title="Programming",
            title_ru="Программирование",
            title_kk="Бағдарламалау",
            credits=5,
        )

    def test_course_created_notification(self):
        result = notify_teacher_course_created.run(
            self.course.id
        )

        self.assertEqual(result, 1)

        self.assertTrue(
            Notification.objects.filter(
                recipient=self.teacher,
                title="Course created: CEL101",
            ).exists()
        )

    def test_new_material_notification(self):
        Enrollment.objects.create(
            student=self.student,
            course=self.course,
            status=Enrollment.Status.APPROVED,
        )

        material = CourseMaterial.objects.create(
            course=self.course,
            title="Lecture 1",
        )

        result = notify_students_new_material.run(
            material.id
        )

        self.assertEqual(result, 1)

        self.assertTrue(
            Notification.objects.filter(
                recipient=self.student,
                title=f"New material #{material.id}",
            ).exists()
        )

    def test_pending_student_receives_no_notification(self):
        Enrollment.objects.create(
            student=self.student,
            course=self.course,
            status=Enrollment.Status.PENDING,
        )

        material = CourseMaterial.objects.create(
            course=self.course,
            title="Lecture 2",
        )

        result = notify_students_new_material.run(
            material.id
        )

        self.assertEqual(result, 0)

        self.assertFalse(
            Notification.objects.filter(
                recipient=self.student,
            ).exists()
        )

    def test_expired_course_deactivation(self):
        self.course.end_date = (
            timezone.localdate() - timedelta(days=1)
        )

        self.course.save(update_fields=["end_date"])

        result = deactivate_expired_courses.run()

        self.course.refresh_from_db()

        self.assertEqual(result, 1)

        self.assertEqual(
            self.course.status,
            Course.Status.INACTIVE,
        )

        self.assertTrue(
            Notification.objects.filter(
                recipient=self.teacher,
                title="Course ended: CEL101",
            ).exists()
        )

    def test_translated_material_notification(self):
        self.student.preferred_language = "ru"

        self.student.save(
            update_fields=["preferred_language"]
        )

        Enrollment.objects.create(
            student=self.student,
            course=self.course,
            status=Enrollment.Status.APPROVED,
        )

        material = CourseMaterial.objects.create(
            course=self.course,
            title="Lecture",
            title_ru="Лекция",
        )

        notify_students_new_material.run(material.id)

        notification = Notification.objects.get(
            recipient=self.student,
            title=f"Новый материал №{material.id}",
        )

        self.assertIn("Лекция", notification.message)
        self.assertIn(
            "Программирование",
            notification.message,
        )

    def test_translated_expired_course_notification(self):
        self.teacher.preferred_language = "kk"

        self.teacher.save(
            update_fields=["preferred_language"]
        )

        self.course.end_date = (
            timezone.localdate() - timedelta(days=1)
        )

        self.course.save(update_fields=["end_date"])

        deactivate_expired_courses.run()

        notification = Notification.objects.get(
            recipient=self.teacher,
            title="Курс аяқталды: CEL101",
        )

        self.assertIn(
            "Бағдарламалау",
            notification.message,
        )


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        }
    }
)
class CoursesAPITest(TestCase):

    def setUp(self):
        cache.clear()

        self.admin = User.objects.create_user(
            username="test_admin",
            role="admin",
        )

        self.teacher = User.objects.create_user(
            username="test_teacher",
            role="teacher",
        )

        self.other_teacher = User.objects.create_user(
            username="other_teacher",
            role="teacher",
        )

        self.student = User.objects.create_user(
            username="test_student",
            role="student",
        )

        self.category = CourseCategory.objects.create(
            name="Programming",
        )

        self.course = Course.objects.create(
            teacher=self.teacher,
            category=self.category,
            code="CS101",
            title="Python Programming",
            title_ru="Программирование на Python",
            title_kk="Python бағдарламалау",
            credits=5,
            status=Course.Status.ACTIVE,
        )

        self.client = APIClient()

    def tearDown(self):
        cache.clear()

    def test_course_list(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get("/api/courses/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["teacher"]["id"],
            self.teacher.id,
        )

    def test_course_list_filters_and_paginates(self):
        Course.objects.create(
            teacher=self.teacher,
            category=self.category,
            code="CS102",
            title="Web Development",
            credits=4,
            status=Course.Status.ACTIVE,
        )
        Course.objects.create(
            teacher=self.teacher,
            category=self.category,
            code="CS103",
            title="Draft Course",
            credits=3,
            status=Course.Status.DRAFT,
        )
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            "/api/courses/",
            {"status": Course.Status.ACTIVE, "page_size": 1},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)
        self.assertEqual(len(response.data["results"]), 1)

    def test_course_detail(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get(
            f"/api/courses/{self.course.id}/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["code"], "CS101")

    @patch("apps.courses.views.notify_teacher_course_created.delay")
    def test_teacher_create_course(self, mock_task):
        self.client.force_authenticate(user=self.teacher)

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                "/api/courses/",
                {
                    "code": "CS102",
                    "title": "Web Development",
                    "credits": 4,
                },
                format="json",
            )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["teacher"], self.teacher.id)

        self.assertTrue(
            Course.objects.filter(code="CS102").exists()
        )

        mock_task.assert_called_once_with(response.data["id"])

    def test_teacher_update_own_course(self):
        self.client.force_authenticate(user=self.teacher)

        response = self.client.patch(
            f"/api/courses/{self.course.id}/",
            {"credits": 6},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.course.refresh_from_db()

        self.assertEqual(self.course.credits, 6)

    def test_teacher_delete_own_course(self):
        self.client.force_authenticate(user=self.teacher)

        response = self.client.delete(
            f"/api/courses/{self.course.id}/"
        )

        self.assertEqual(response.status_code, 204)

        self.assertFalse(
            Course.objects.filter(pk=self.course.id).exists()
        )

    def test_student_cannot_create_course(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.post(
            "/api/courses/",
            {
                "code": "CS103",
                "title": "Test Course",
                "credits": 3,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_teacher_cannot_update_other_course(self):
        self.client.force_authenticate(user=self.other_teacher)

        response = self.client.patch(
            f"/api/courses/{self.course.id}/",
            {"credits": 10},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_teacher_cannot_delete_other_course(self):
        self.client.force_authenticate(user=self.other_teacher)

        response = self.client.delete(
            f"/api/courses/{self.course.id}/"
        )

        self.assertEqual(response.status_code, 403)

    def test_category_crud(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            "/api/categories/",
            {"name": "Mathematics"},
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        category_id = response.data["id"]
        url = f"/api/categories/{category_id}/"

        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        response = self.client.patch(
            url,
            {"name": "Applied Mathematics"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["name"],
            "Applied Mathematics",
        )

        response = self.client.delete(url)
        self.assertEqual(response.status_code, 204)

    @patch("apps.courses.views.notify_students_new_material.delay")
    def test_material_crud(self, mock_task):
        self.client.force_authenticate(user=self.teacher)

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                "/api/materials/",
                {
                    "course": self.course.id,
                    "title": "Python Lecture",
                },
                format="json",
            )

        self.assertEqual(response.status_code, 201)

        material_id = response.data["id"]
        url = f"/api/materials/{material_id}/"

        mock_task.assert_called_once_with(material_id)

        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        response = self.client.patch(
            url,
            {"title": "Updated Lecture"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["title"],
            "Updated Lecture",
        )

        response = self.client.delete(url)
        self.assertEqual(response.status_code, 204)

    def test_student_my_courses(self):
        Enrollment.objects.create(
            student=self.student,
            course=self.course,
            status=Enrollment.Status.APPROVED,
        )

        other_course = Course.objects.create(
            teacher=self.teacher,
            code="CS104",
            title=self.course.title,
            credits=3,
        )

        Enrollment.objects.create(
            student=self.student,
            course=other_course,
            status=Enrollment.Status.PENDING,
        )

        self.client.force_authenticate(user=self.student)

        response = self.client.get(
            "/api/courses/my-courses/"
        )

        self.assertEqual(response.status_code, 200)

        course_ids = [
            item["id"] for item in response.data
        ]

        self.assertIn(self.course.id, course_ids)
        self.assertNotIn(other_course.id, course_ids)

    def test_course_activation(self):
        self.client.force_authenticate(user=self.teacher)

        response = self.client.post(
            f"/api/courses/{self.course.id}/deactivate/"
        )

        self.assertEqual(response.status_code, 200)

        self.course.refresh_from_db()

        self.assertEqual(
            self.course.status,
            Course.Status.INACTIVE,
        )

        response = self.client.post(
            f"/api/courses/{self.course.id}/activate/"
        )

        self.assertEqual(response.status_code, 200)

        self.course.refresh_from_db()

        self.assertEqual(
            self.course.status,
            Course.Status.ACTIVE,
        )

    def test_cache_hit_and_miss(self):
        self.client.force_authenticate(user=self.student)

        first_response = self.client.get("/api/courses/")
        second_response = self.client.get("/api/courses/")

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)

        self.assertEqual(first_response["X-Cache"], "MISS")
        self.assertEqual(second_response["X-Cache"], "HIT")

    def test_cache_invalidation_after_update(self):
        self.client.force_authenticate(user=self.teacher)

        self.client.get("/api/courses/")

        response = self.client.get("/api/courses/")

        self.assertEqual(response["X-Cache"], "HIT")

        with self.captureOnCommitCallbacks(execute=True):
            self.course.title = "Updated Programming"
            self.course.save(update_fields=["title"])

        response = self.client.get("/api/courses/")

        self.assertEqual(response["X-Cache"], "MISS")

        self.assertContains(
            response,
            "Updated Programming",
        )

    def test_course_translations(self):
        translations = {
            "en": "Python Programming",
            "ru": "Программирование на Python",
            "kk": "Python бағдарламалау",
        }

        for language, expected_title in translations.items():
            with self.subTest(language=language):
                with override(language):
                    data = CourseReadSerializer(self.course).data

                    self.assertEqual(
                        data["title"],
                        expected_title,
                    )


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        }
    }
)
class CoursesCeleryTest(TestCase):

    def setUp(self):
        self.teacher = User.objects.create_user(
            username="celery_teacher",
            role="teacher",
        )

        self.student = User.objects.create_user(
            username="celery_student",
            role="student",
        )

        self.course = Course.objects.create(
            teacher=self.teacher,
            code="CEL101",
            title="Programming",
            title_ru="Программирование",
            title_kk="Бағдарламалау",
            credits=5,
        )

    def test_course_created_notification(self):
        result = notify_teacher_course_created.run(
            self.course.id
        )

        self.assertEqual(result, 1)

        self.assertTrue(
            Notification.objects.filter(
                recipient=self.teacher,
                title="Course created: CEL101",
            ).exists()
        )

    def test_new_material_notification(self):
        Enrollment.objects.create(
            student=self.student,
            course=self.course,
            status=Enrollment.Status.APPROVED,
        )

        material = CourseMaterial.objects.create(
            course=self.course,
            title="Lecture 1",
        )

        result = notify_students_new_material.run(
            material.id
        )

        self.assertEqual(result, 1)

        self.assertTrue(
            Notification.objects.filter(
                recipient=self.student,
                title=f"New material #{material.id}",
            ).exists()
        )

    def test_pending_student_receives_no_notification(self):
        Enrollment.objects.create(
            student=self.student,
            course=self.course,
            status=Enrollment.Status.PENDING,
        )

        material = CourseMaterial.objects.create(
            course=self.course,
            title="Lecture 2",
        )

        result = notify_students_new_material.run(
            material.id
        )

        self.assertEqual(result, 0)

        self.assertFalse(
            Notification.objects.filter(
                recipient=self.student,
            ).exists()
        )

    def test_expired_course_deactivation(self):
        self.course.end_date = (
            timezone.localdate() - timedelta(days=1)
        )

        self.course.save(update_fields=["end_date"])

        result = deactivate_expired_courses.run()

        self.course.refresh_from_db()

        self.assertEqual(result, 1)

        self.assertEqual(
            self.course.status,
            Course.Status.INACTIVE,
        )

        self.assertTrue(
            Notification.objects.filter(
                recipient=self.teacher,
                title="Course ended: CEL101",
            ).exists()
        )

    def test_translated_material_notification(self):
        self.student.preferred_language = "ru"

        self.student.save(
            update_fields=["preferred_language"]
        )

        Enrollment.objects.create(
            student=self.student,
            course=self.course,
            status=Enrollment.Status.APPROVED,
        )

        material = CourseMaterial.objects.create(
            course=self.course,
            title="Lecture",
            title_ru="Лекция",
        )

        notify_students_new_material.run(material.id)

        notification = Notification.objects.get(
            recipient=self.student,
            title=f"Новый материал №{material.id}",
        )

        self.assertIn("Лекция", notification.message)
        self.assertIn(
            "Программирование",
            notification.message,
        )

    def test_translated_expired_course_notification(self):
        self.teacher.preferred_language = "kk"

        self.teacher.save(
            update_fields=["preferred_language"]
        )

        self.course.end_date = (
            timezone.localdate() - timedelta(days=1)
        )

        self.course.save(update_fields=["end_date"])

        deactivate_expired_courses.run()

        notification = Notification.objects.get(
            recipient=self.teacher,
            title="Курс аяқталды: CEL101",
        )

        self.assertIn(
            "Бағдарламалау",
            notification.message,
        )