from datetime import time
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import StudentProfile, TeacherProfile
from apps.courses.models import Course, CourseCategory
from apps.enrollments.models import Enrollment, Group, Schedule

User = get_user_model()


class Command(BaseCommand):
    help = "Seed students, teachers, groups, courses, schedules, and enrollments idempotently."

    @transaction.atomic
    def handle(self, *args, **options):
        Group.objects.get_or_create(
            name="CS-23B",
            defaults={"specialty": "Automation and Control"},
        )

        teacher, teacher_created = User.objects.get_or_create(
            username="teacher_seed",
            defaults={
                "email": "teacher.seed@example.com",
                "first_name": "Aidar",
                "last_name": "Kenzhebek",
                "role": User.Role.TEACHER,
            },
        )
        if teacher_created:
            teacher.set_password("SeedPass123!")
            teacher.save(update_fields=["password"])

        TeacherProfile.objects.get_or_create(
            user=teacher,
            defaults={
                "department": "Automation & Control",
                "position": "Senior Lecturer",
            },
        )

        student1, s1_created = User.objects.get_or_create(
            username="student_seed_1",
            defaults={
                "email": "student1.seed@example.com",
                "first_name": "Dana",
                "last_name": "Sadykova",
                "role": User.Role.STUDENT,
            },
        )
        if s1_created:
            student1.set_password("SeedPass123!")
            student1.save(update_fields=["password"])

        StudentProfile.objects.get_or_create(
            user=student1,
            defaults={
                "student_id": "23B031716",
                "faculty": "IT & Engineering",
                "year_of_study": 3,
            },
        )

        student2, s2_created = User.objects.get_or_create(
            username="student_seed_2",
            defaults={
                "email": "student2.seed@example.com",
                "first_name": "Timur",
                "last_name": "Nurpeisov",
                "role": User.Role.STUDENT,
            },
        )
        if s2_created:
            student2.set_password("SeedPass123!")
            student2.save(update_fields=["password"])

        StudentProfile.objects.get_or_create(
            user=student2,
            defaults={
                "student_id": "23B031799",
                "faculty": "IT & Engineering",
                "year_of_study": 3,
            },
        )

        category, _ = CourseCategory.objects.get_or_create(
            name="Web & Backend",
            defaults={
                "name_ru": "Веб и бэкенд",
                "name_kk": "Веб және бэкенд",
                "description": "Backend and distributed systems courses",
            },
        )

        course1, _ = Course.objects.get_or_create(
            code="SEED101",
            defaults={
                "teacher": teacher,
                "category": category,
                "title": "Django REST & Architecture",
                "title_ru": "Django REST и архитектура",
                "title_kk": "Django REST және архитектура",
                "description": "Seeded course for enrollments verification",
                "credits": 5,
                "semester": "Fall",
                "status": Course.Status.ACTIVE,
            },
        )

        course2, _ = Course.objects.get_or_create(
            code="SEED102",
            defaults={
                "teacher": teacher,
                "category": category,
                "title": "Distributed Systems & Queues",
                "title_ru": "Распределённые системы и очереди",
                "title_kk": "Үлестірілген жүйелер және кезектер",
                "description": "Seeded secondary course",
                "credits": 4,
                "semester": "Fall",
                "status": Course.Status.ACTIVE,
            },
        )

        Schedule.objects.get_or_create(
            course=course1,
            day_of_week=Schedule.DayOfWeek.MONDAY,
            start_time=time(10, 0),
            end_time=time(11, 20),
            defaults={"classroom": "A-204"},
        )

        Enrollment.objects.get_or_create(
            student=student1,
            course=course1,
            defaults={"status": Enrollment.Status.APPROVED},
        )
        Enrollment.objects.get_or_create(
            student=student1,
            course=course2,
            defaults={"status": Enrollment.Status.PENDING},
        )
        Enrollment.objects.get_or_create(
            student=student2,
            course=course1,
            defaults={"status": Enrollment.Status.APPROVED},
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"[{timezone.now().isoformat()}] Seed completed idempotently."
            )
        )
