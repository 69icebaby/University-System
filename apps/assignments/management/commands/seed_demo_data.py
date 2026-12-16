import random

from datetime import time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import StudentProfile, TeacherProfile
from apps.assignments.models import Assignment, Grade, Submission, SubmissionFile
from apps.courses.models import Course, CourseCategory, CourseMaterial
from apps.enrollments.models import Enrollment, Group, Schedule
from apps.notifications.models import Announcement, Notification


User = get_user_model()


class Command(BaseCommand):
    help = "Reset application data and create a realistic demo dataset."

    @transaction.atomic
    def handle(self, *args, **options):
        self.rng = random.Random(42)
        self.clear_data()

        teachers = self.create_teachers()
        students = self.create_students()
        categories = self.create_categories()
        courses = self.create_courses(teachers, categories)

        self.create_materials(courses)
        self.create_groups()
        self.create_enrollments(students, courses)
        self.create_schedules(courses)

        assignments = self.create_assignments(courses)
        submissions = self.create_submissions(assignments, students)
        self.create_submission_files(submissions)
        self.create_grades(submissions, teachers)

        announcements = self.create_announcements(teachers)
        self.create_notifications(announcements, students, teachers)

        self.stdout.write(self.style.SUCCESS("Demo data created successfully."))
        self.randomize_timestamps()
        self.print_counts()

    def clear_data(self):
        for submission_file in SubmissionFile.objects.all():
            submission_file.file.delete(save=False)

        Notification.objects.all().delete()
        Announcement.objects.all().delete()

        Grade.objects.all().delete()
        SubmissionFile.objects.all().delete()
        Submission.objects.all().delete()
        Assignment.objects.all().delete()

        Enrollment.objects.all().delete()
        Schedule.objects.all().delete()
        CourseMaterial.objects.all().delete()
        Course.objects.all().delete()
        CourseCategory.objects.all().delete()
        Group.objects.all().delete()

        StudentProfile.objects.all().delete()
        TeacherProfile.objects.all().delete()

        User.objects.filter(is_superuser=False).delete()

    def create_teachers(self):
        data = [
            ("teacher1", "Ayan", "Suleimenov", "Computer Science", "Senior Lecturer", "en"),
            ("teacher2", "Dana", "Kassymova", "Information Systems", "Lecturer", "kk"),
            ("teacher3", "Arman", "Bekov", "Software Engineering", "Professor", "ru"),
        ]

        teachers = []

        for username, first, last, department, position, language in data:
            user = User.objects.create_user(
                username=username,
                email=f"{username}@demo.edu",
                password="Demo12345!",
                first_name=first,
                last_name=last,
                role="teacher",
                preferred_language=language,
            )

            teachers.append(
                TeacherProfile.objects.create(
                    user=user,
                    department=department,
                    position=position,
                )
            )

        return teachers

    def create_students(self):
        data = [
            ("student1", "Alikhan", "Nurgali", "STU-2026-001", "Computer Science", 1, "en"),
            ("student2", "Aruzhan", "Omarova", "STU-2026-002", "Information Systems", 2, "kk"),
            ("student3", "Dias", "Saparov", "STU-2026-003", "Software Engineering", 3, "ru"),
            ("student4", "Amina", "Tulegen", "STU-2026-004", "Computer Science", 2, "en"),
            ("student5", "Nursultan", "Aliyev", "STU-2026-005", "Information Systems", 1, "kk"),
            ("student6", "Madina", "Serik", "STU-2026-006", "Software Engineering", 4, "ru"),
            ("student7", "Timur", "Askar", "STU-2026-007", "Computer Science", 3, "en"),
        ]

        students = []

        for username, first, last, student_id, faculty, year, language in data:
            user = User.objects.create_user(
                username=username,
                email=f"{username}@demo.edu",
                password="Demo12345!",
                first_name=first,
                last_name=last,
                role="student",
                preferred_language=language,
            )

            students.append(
                StudentProfile.objects.create(
                    user=user,
                    student_id=student_id,
                    faculty=faculty,
                    year_of_study=year,
                )
            )

        return students

    def create_categories(self):
        data = [
            ("Programming", "Программирование", "Бағдарламалау"),
            ("Databases", "Базы данных", "Деректер қоры"),
            ("Cybersecurity", "Кибербезопасность", "Киберқауіпсіздік"),
            ("Mathematics", "Математика", "Математика"),
        ]

        return [
            CourseCategory.objects.create(
                name=name,
                name_ru=name_ru,
                name_kk=name_kk,
                description=f"Courses related to {name.lower()}.",
                description_ru=f"Курсы по направлению: {name_ru.lower()}.",
                description_kk=f"{name_kk} бағыты бойынша курстар.",
            )
            for name, name_ru, name_kk in data
        ]

    def create_courses(self, teachers, categories):
        data = [
            ("CS101", "Introduction to Programming", "Программирование", "Бағдарламалауға кіріспе", 5, 0, 0),
            ("CS102", "Object-Oriented Programming", "ООП", "Объектіге бағытталған бағдарламалау", 5, 0, 1),
            ("CS201", "Data Structures", "Структуры данных", "Деректер құрылымы", 5, 0, 2),
            ("DB101", "Database Systems", "Базы данных", "Деректер қоры жүйелері", 4, 1, 1),
            ("DB201", "Advanced SQL", "Продвинутый SQL", "Кеңейтілген SQL", 4, 1, 2),
            ("CY101", "Cybersecurity Essentials", "Основы кибербезопасности", "Киберқауіпсіздік негіздері", 4, 2, 0),
            ("SE201", "Software Engineering", "Программная инженерия", "Бағдарламалық инженерия", 5, 0, 2),
            ("MA101", "Discrete Mathematics", "Дискретная математика", "Дискретті математика", 3, 3, 1),
        ]

        courses = []

        for index, item in enumerate(data):
            code, title, title_ru, title_kk, credits, category_index, teacher_index = item

            courses.append(
                Course.objects.create(
                    code=code,
                    title=title,
                    title_ru=title_ru,
                    title_kk=title_kk,
                    description=f"Study materials and practical work for {title}.",
                    description_ru=f"Учебные материалы и практические занятия: {title_ru}.",
                    description_kk=f"{title_kk} пәні бойынша оқу материалдары мен практикалық жұмыстар.",
                    credits=credits,
                    semester="Fall 2026" if index % 2 == 0 else "Spring 2027",
                    status=["active", "active", "active", "active", "inactive", "draft", "active", "active"][index],
                    teacher=teachers[teacher_index].user,
                    category=categories[category_index],
                    end_date=timezone.localdate() + timedelta(days=90 + index * 7),
                )
            )

        return courses

    def create_materials(self, courses):
        for course in courses:
            for number in range(1, 3):
                CourseMaterial.objects.create(
                    course=course,
                    title=f"{course.title} - Material {number}",
                    title_ru=f"{course.title_ru} - Материал {number}",
                    title_kk=f"{course.title_kk} - Материал {number}",
                    description=f"Study material {number} for {course.title}.",
                    description_ru=f"Учебный материал {number}: {course.title_ru}.",
                    description_kk=f"{course.title_kk} пәніне арналған {number}-материал.",
                    file=f"materials/{course.code.lower()}-material-{number}.pdf",
                    material_type="lecture" if number == 1 else "exercise",
                )

    def create_groups(self):
        data = [
            ("CS-24-1", "Computer Systems and Software"),
            ("CS-24-2", "Computer Systems and Software"),
            ("IS-24-1", "Information Systems"),
            ("SE-24-1", "Software Engineering"),
            ("CS-25-1", "Computer Systems and Software"),
        ]

        for name, specialty in data:
            Group.objects.create(name=name, specialty=specialty)

    def create_enrollments(self, students, courses):
        for course_index, course in enumerate(courses):
            for offset in range(3):
                student = students[(course_index + offset) % len(students)]

                Enrollment.objects.create(
                    student=student.user,
                    course=course,
                    status="approved",
                )

            pending_student = students[(course_index + 3) % len(students)]
            rejected_student = students[(course_index + 4) % len(students)]

            Enrollment.objects.create(
                student=pending_student.user,
                course=course,
                status="pending",
            )

            Enrollment.objects.create(
                student=rejected_student.user,
                course=course,
                status="rejected",
            )

    def create_schedules(self, courses):
        for index, course in enumerate(courses):
            for session in range(2):
                start_hour = 9 + (index % 4) * 2 + session
                Schedule.objects.create(
                    course=course,
                    day_of_week=(index + session) % 6 + 1,
                    start_time=time(start_hour, 0),
                    end_time=time(start_hour + 1, 30),
                    classroom=f"B{100 + index + session}",
                )

    def create_assignments(self, courses):
        assignments = []

        for index in range(12):
            course = courses[index % len(courses)]
            assignments.append(
                Assignment.objects.create(
                    course=course,
                    title=f"{course.title} - Assignment {index + 1}",
                    description=f"Complete the practical assignment for {course.title}.",
                    due_date=timezone.now() + timedelta(days=index - 3),
                    max_score=Decimal("100.00"),
                )
            )

        return assignments

    def create_submissions(self, assignments, students):
        submissions = []

        for index, assignment in enumerate(assignments):
            approved_user_ids = Enrollment.objects.filter(
                course=assignment.course,
                status="approved",
            ).values_list("student_id", flat=True)

            eligible_students = list(
                StudentProfile.objects.filter(user_id__in=approved_user_ids)
            )

            submission_count = 2 if index < 6 else 1

            for offset in range(submission_count):
                student = eligible_students[
                    (index + offset) % len(eligible_students)
                ]

                is_draft = (index + offset) % 7 == 0
                is_late = (
                    not is_draft
                    and assignment.due_date is not None
                    and assignment.due_date < timezone.now()
                )

                if is_draft:
                    status = "DRAFT"
                    submitted_at = None
                elif is_late:
                    status = "LATE"
                    submitted_at = assignment.due_date + timedelta(days=1)
                else:
                    status = "SUBMITTED"
                    submitted_at = min(
                        timezone.now() - timedelta(days=index + offset + 1),
                        assignment.due_date or timezone.now(),
                    )

                submissions.append(
                    Submission.objects.create(
                        assignment=assignment,
                        student=student,
                        content=(
                            f"Demo submission for {assignment.title}."
                        ),
                        submitted_at=submitted_at,
                        status=status,
                    )
                )

        return submissions

    def create_submission_files(self, submissions):
        for index, submission in enumerate(submissions[:8]):
            filename = f"solution-{index + 1}.txt"

            SubmissionFile.objects.create(
                submission=submission,
                filename=filename,
                file=ContentFile(
                    f"Demo solution for {submission.assignment.title}.\n",
                    name=filename,
                ),
            )

    def create_grades(self, submissions, teachers):
        graded_submissions = [
            submission
            for submission in submissions
            if submission.status in ("SUBMITTED", "LATE")
        ]
    
        for index, submission in enumerate(graded_submissions[:10]):
            Grade.objects.create(
                submission=submission,
                graded_by=teachers[index % len(teachers)],
                score=Decimal(str(75 + (index * 2) % 26)),
                feedback="Good work. Review the material and keep practicing.",
            )

    def create_announcements(self, teachers):
        data = [
            ("Welcome to the new semester", "Welcome! Please check your course schedules and materials."),
            ("Library maintenance", "The university library will have scheduled maintenance this week."),
            ("Exam preparation", "Review your course materials and submit outstanding assignments."),
            ("Course registration", "Please verify your course enrollment information."),
        ]

        announcements = []

        for index, (title, body) in enumerate(data):
            announcements.append(
                Announcement.objects.create(
                    title=title,
                    body=body,
                    created_by=teachers[index % len(teachers)].user,
                    is_published=True,
                )
            )

        return announcements

    def create_notifications(self, announcements, students, teachers):
        recipients = [student.user for student in students] + [
            teacher.user for teacher in teachers
        ]

        for index, announcement in enumerate(announcements):
            for recipient_index in range(5):
                recipient = recipients[(index * 5 + recipient_index) % len(recipients)]

                Notification.objects.create(
                    recipient=recipient,
                    announcement=announcement,
                    title=announcement.title,
                    message=announcement.body,
                    is_read=(recipient_index % 2 == 0),
                    delivery_status="sent" if recipient_index % 2 == 0 else "pending",
                    delivered_at=timezone.now() if recipient_index % 2 == 0 else None,
                )

    def randomize_timestamps(self):
        models_fields = [
            (User, "date_joined"),
            (Course, "created_at"),
            (CourseMaterial, "created_at"),
            (Enrollment, "enrolled_at"),
            (Assignment, "created_at"),
            (Assignment, "updated_at"),
            (Submission, "submitted_at"),
            (SubmissionFile, "uploaded_at"),
            (Grade, "graded_at"),
            (Announcement, "created_at"),
            (Notification, "created_at"),
        ]

        now = timezone.now()

        for model, field in models_fields:
            for obj in model.objects.all():
                if getattr(obj, field) is None:
                    continue

                timestamp = now - timedelta(
                    seconds=self.rng.randint(0, 30 * 24 * 60 * 60)
                )

                model.objects.filter(pk=obj.pk).update(**{field: timestamp})

    def print_counts(self):
        counts = [
            ("Users", User.objects.count()),
            ("Student profiles", StudentProfile.objects.count()),
            ("Teacher profiles", TeacherProfile.objects.count()),
            ("Course categories", CourseCategory.objects.count()),
            ("Courses", Course.objects.count()),
            ("Course materials", CourseMaterial.objects.count()),
            ("Groups", Group.objects.count()),
            ("Enrollments", Enrollment.objects.count()),
            ("Schedules", Schedule.objects.count()),
            ("Assignments", Assignment.objects.count()),
            ("Submissions", Submission.objects.count()),
            ("Submission files", SubmissionFile.objects.count()),
            ("Grades", Grade.objects.count()),
            ("Announcements", Announcement.objects.count()),
            ("Notifications", Notification.objects.count()),
        ]

        for label, count in counts:
            self.stdout.write(f"{label}: {count}")
