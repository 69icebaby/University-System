import json
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import StudentProfile, TeacherProfile, User
from apps.courses.models import Course
from apps.enrollments.models import Enrollment
from .permissions import AccountPermissions


@override_settings(CACHES={"default": {
    "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
    "LOCATION": "accounts-test-cache",
}})
class AccountsApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.student = User.objects.create_user(
            username="student-one", password="TestPass#4401", role=User.Role.STUDENT,
            email="student@example.test")
        self.teacher = User.objects.create_user(
            username="teacher-one", password="TestPass#4402", role=User.Role.TEACHER)
        StudentProfile.objects.create(user=self.student, student_id="S-100", faculty="Engineering", year_of_study=1)
        self.admin = User.objects.create_user(
            username="admin-one", password="TestPass#4403", role=User.Role.ADMIN)
        TeacherProfile.objects.create(user=self.teacher, department="Computer Science", position="Lecturer")
        self.course = Course.objects.create(
            teacher=self.teacher, code="CS-101", title="Introduction", credits=3)
        Enrollment.objects.create(
            student=self.student, course=self.course, status=Enrollment.Status.APPROVED)

    @patch("apps.accounts.views.send_welcome_message.delay")
    def test_registration_creates_student_and_queues_welcome(self, task):
        response = self.client.post(
            "/api/accounts/register/",
            data=json.dumps({"username": "new-student", "password": "ValidPass#2391",
                             "email": "new@example.test", "preferred_language": "kk"}),
            content_type="application/json")

        self.assertEqual(response.status_code, 201)
        created = User.objects.get(username="new-student")
        self.assertEqual(created.role, User.Role.STUDENT)
        self.assertEqual(created.preferred_language, "kk")
        task.assert_called_once_with(created.pk)

    def test_bearer_token_authenticates_me_endpoint(self):
        response = self.client.post(
            "/api/accounts/login/",
            data=json.dumps({"username": "student-one", "password": "TestPass#4401"}),
            content_type="application/json")
        self.assertEqual(response.status_code, 200, response.content)
        token = response.json()["token"]

        response = self.client.get("/api/accounts/me/", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertTrue(response.wsgi_request.user.is_authenticated, repr(response.wsgi_request.user))
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["username"], "student-one")

    def test_student_can_create_and_update_own_profile_only(self):
        profile_owner = User.objects.create_user(username="profile-owner", password="TestPass#4405")
        self.client.force_login(profile_owner)
        response = self.client.post(
            "/api/accounts/students/",
            data=json.dumps({"student_id": "S-101", "faculty": "Engineering", "year_of_study": 2}),
            content_type="application/json")
        self.assertEqual(response.status_code, 201)
        profile_id = response.json()["id"]

        response = self.client.patch(
            f"/api/accounts/students/{profile_id}/",
            data=json.dumps({"faculty": "Science", "student_id": "S-101", "year_of_study": 3}),
            content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["year_of_study"], 3)

        self.client.force_login(self.student)
        self.assertEqual(self.client.get(f"/api/accounts/students/{profile_id}/").status_code, 403)

    def test_teacher_only_sees_students_enrolled_in_their_courses(self):
        other = User.objects.create_user(username="other-student", password="TestPass#4404")
        StudentProfile.objects.create(user=other, student_id="S-202", faculty="Arts", year_of_study=1)
        self.client.force_login(self.teacher)

        response = self.client.get("/api/accounts/students/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["user"] for row in response.json()], [self.student.pk])

    def test_only_admin_can_list_users_and_manage_accounts(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.get("/api/accounts/users/").status_code, 403)

        self.client.force_login(self.admin)
        response = self.client.post(
            "/api/accounts/users/",
            data=json.dumps({"username": "new-teacher", "password": "ValidPass#2392",
                             "role": "teacher", "preferred_language": "ru"}),
            content_type="application/json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["role"], "teacher")
        self.assertEqual(response.json()["preferred_language"], "ru")

    @patch("apps.accounts.views.send_password_reset_code.delay")
    @patch("apps.accounts.views.secrets.randbelow", return_value=1234)
    def test_password_reset_uses_one_time_code(self, _random, task):
        self.client.post(
            "/api/accounts/password-reset/",
            data=json.dumps({"email": "student@example.test"}), content_type="application/json")
        task.assert_called_once()
        response = self.client.post(
            "/api/accounts/password-reset/confirm/",
            data=json.dumps({"email": "student@example.test", "code": "001234",
                             "password": "NewValidPass#482"}), content_type="application/json")
        self.assertEqual(response.status_code, 200)
        self.student.refresh_from_db()
        self.assertTrue(self.student.check_password("NewValidPass#482"))

    def test_custom_permission_methods_check_access_and_ownership(self):
        policy = AccountPermissions()
        request = type("Request", (), {"user": self.student})()
        profile = StudentProfile.objects.get(user=self.student)
        self.assertTrue(policy.has_permission(request, "student_profile"))
        self.assertTrue(policy.has_object_permission(request, "student_profile", profile))
        self.assertFalse(policy.has_permission(request, "list_users"))
