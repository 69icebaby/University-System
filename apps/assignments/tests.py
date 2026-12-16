from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import StudentProfile, TeacherProfile
from apps.assignments.models import Assignment, Submission, Grade
from apps.courses.models import Course
from apps.enrollments.models import Enrollment

from unittest.mock import patch

User = get_user_model()


class AssignmentAPITests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.teacher = User.objects.create_user(
            username="teacher",
            password="testpass123",
            role="teacher",
        )
        cls.teacher_profile = TeacherProfile.objects.create(
            user=cls.teacher,
            department="Computer Science",
            position="Lecturer",
        )

        cls.student = User.objects.create_user(
            username="student",
            password="testpass123",
            role="student",
        )
        cls.student_profile = StudentProfile.objects.create(
            user=cls.student,
            student_id="ST001",
            faculty="Engineering",
            year_of_study=1,
        )

        cls.admin = User.objects.create_user(
            username="admin",
            password="testpass123",
            role="admin",
        )

        cls.course = Course.objects.create(
            teacher=cls.teacher,
            code="CS101",
            title="Programming",
            credits=3,
        )

        Enrollment.objects.create(
            student=cls.student,
            course=cls.course,
            status=Enrollment.Status.APPROVED,
        )

        cls.assignment = Assignment.objects.create(
            course=cls.course,
            title="First Assignment",
            description="Test assignment",
            max_score=100,
        )

    def setUp(self):
        self.client = APIClient()

    def test_student_can_view_enrolled_course_assignments(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get("/api/assignments/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_student_cannot_create_assignment(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.post(
            "/api/assignments/",
            {
                "course": self.course.id,
                "title": "Unauthorized Assignment",
                "description": "Should not be created",
                "max_score": 100,
            },
        )

        self.assertEqual(response.status_code, 403)

    def test_teacher_can_create_assignment(self):
        self.client.force_authenticate(user=self.teacher)

        response = self.client.post(
            "/api/assignments/",
            {
                "course": self.course.id,
                "title": "New Assignment",
                "description": "Created by teacher",
                "max_score": 100,
            },
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(
            Assignment.objects.filter(title="New Assignment").exists()
        )


    def test_student_can_submit_assignment(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.post(
            "/api/assignments/submissions/",
            {
                "assignment": self.assignment.id,
                "content": "My assignment answer",
            },
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            Submission.objects.get(id=response.data["id"]).student,
            self.student_profile,
        )

    def test_teacher_can_view_course_submissions(self):
        submission = Submission.objects.create(
            assignment=self.assignment,
            student=self.student_profile,
            content="My assignment answer",
            status=Submission.Status.SUBMITTED,
        )

        self.client.force_authenticate(user=self.teacher)

        response = self.client.get("/api/assignments/submissions/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], submission.id)


    def test_teacher_can_grade_submission(self):
        submission = Submission.objects.create(
            assignment=self.assignment,
            student=self.student_profile,
            content="My answer",
            status=Submission.Status.SUBMITTED,
        )

        self.client.force_authenticate(user=self.teacher)

        with patch("apps.assignments.api.views.notify_student_graded.delay"):
            response = self.client.post(
                "/api/assignments/grades/",
                {
                    "submission": submission.id,
                    "score": "85.00",
                    "feedback": "Good work",
                },
            )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(
            Grade.objects.filter(
                submission=submission,
                score=85,
                graded_by=self.teacher_profile,
            ).exists()
        )

    def test_grade_cannot_exceed_maximum_score(self):
        submission = Submission.objects.create(
            assignment=self.assignment,
            student=self.student_profile,
            content="My answer",
        )

        self.client.force_authenticate(user=self.teacher)

        response = self.client.post(
            "/api/assignments/grades/",
            {
                "submission": submission.id,
                "score": "150.00",
                "feedback": "Invalid score",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Grade.objects.filter(submission=submission).exists())

    def test_student_cannot_grade_submission(self):
        submission = Submission.objects.create(
            assignment=self.assignment,
            student=self.student_profile,
            content="My answer",
        )

        self.client.force_authenticate(user=self.student)

        response = self.client.post(
            "/api/assignments/grades/",
            {
                "submission": submission.id,
                "score": "85.00",
            },
        )

        self.assertEqual(response.status_code, 403)


    def test_admin_can_view_all_grades(self):
        submission = Submission.objects.create(
            assignment=self.assignment,
            student=self.student_profile,
            content="My answer",
        )
        Grade.objects.create(
            submission=submission,
            graded_by=self.teacher_profile,
            score=85,
        )

        self.client.force_authenticate(user=self.admin)

        response = self.client.get("/api/assignments/grades/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_admin_cannot_create_grades(self):
        submission = Submission.objects.create(
            assignment=self.assignment,
            student=self.student_profile,
            content="My answer",
        )

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            "/api/assignments/grades/",
            {
                "submission": submission.id,
                "score": "90.00",
            },
        )

        self.assertEqual(response.status_code, 403)
