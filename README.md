# University Management System

A Django REST Framework application for managing university operations, including user accounts, courses, student enrollment, assignments, submissions, grading, and notifications.

The project provides role-based access control, multilingual support, API filtering and pagination, Redis caching, asynchronous background tasks with Celery, and an administrative interface.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Features](#features)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Application Modules](#application-modules)
- [User Roles and Permissions](#user-roles-and-permissions)
- [Database Models](#database-models)
- [API Reference](#api-reference)
- [Filtering, Search, and Pagination](#filtering-search-and-pagination)
- [Authentication](#authentication)
- [Internationalization](#internationalization)
- [Caching and Rate Limiting](#caching-and-rate-limiting)
- [Background Processing](#background-processing)
- [Django Administration](#django-administration)
- [Installation and Setup](#installation-and-setup)
- [Environment Configuration](#environment-configuration)
- [Demo Data](#demo-data)
- [Running the Application](#running-the-application)
- [API Documentation](#api-documentation)
- [Testing and Validation](#testing-and-validation)
- [Example API Requests](#example-api-requests)

---

## Project Overview

The University Management System provides a centralized platform for managing academic activities.

It supports three primary user roles:

- **Students** — browse courses, enroll in courses, access assignments, submit work, and view grades.
- **Teachers** — manage their courses, create assignments, review submissions, grade students, and publish announcements.
- **Administrators** — manage users and university data with broader access privileges.

The application is organized into five Django applications:

| Application | Responsibility |
|---|---|
| Accounts | User authentication, profiles, roles, and account management |
| Courses | Course categories, courses, and learning materials |
| Enrollments | Student enrollment, groups, and schedules |
| Assignments | Assignments, submissions, uploaded files, and grades |
| Notifications | Notifications, announcements, and delivery management |

---

## Features

### Account Management
- Custom Django user model.
- Student, teacher, and administrator roles.
- Student and teacher profiles.
- Registration, login, and logout endpoints.
- Current-user information endpoint.
- Password reset and confirmation.
- Role-based access control.
- User-specific preferred language.

### Course Management
- Course category management.
- Course creation and modification.
- Course materials and learning resources.
- Course ownership assigned to teachers.
- Course status management.
- Course activation and expiration handling.
- Course-specific enrollment relationships.
- Multilingual course information.

### Enrollment Management
- Student enrollment requests.
- Enrollment approval and rejection statuses.
- Enrollment cancellation.
- Duplicate enrollment prevention.
- Group management.
- Course schedules.
- Enrollment statistics recalculation.

### Assignment Management
- Assignment creation and management.
- Assignment deadlines and maximum scores.
- Student submissions.
- Draft, submitted, and late submission statuses.
- Submission file uploads.
- Submission ownership validation.
- Grade management.
- Teacher feedback.
- Grade notifications.

### Notification Management
- Individual notifications.
- Announcements.
- Announcement distribution.
- Notification read status.
- Email delivery.
- Delivery status tracking.
- Automatic retries after delivery failures.
- Scheduled notification maintenance.

### Infrastructure
- Redis-backed caching.
- Celery background tasks.
- Celery Beat periodic tasks.
- Request rate limiting.
- API filtering.
- API pagination.
- OpenAPI schema generation.
- Swagger UI and ReDoc.
- Django Unfold administration interface.
- English, Russian, and Kazakh language support.

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Programming language |
| Django 6.1.2 | Backend framework |
| Django REST Framework 3.18.3 | REST API |
| Django Filter 25.2 | API filtering |
| Redis 8.2.0 | Cache and Celery broker |
| Celery 5.7.0 | Background task processing |
| drf-spectacular 0.30.0 | OpenAPI documentation |
| Django Unfold | Administrative interface |
| SQLite | Development database |

Dependencies are maintained in the `requirements/` directory.

---

## Project Structure

```text
University-System/
│
├── apps/
│   ├── accounts/
│   │   ├── migrations/
│   │   ├── admin.py
│   │   ├── models.py
│   │   ├── permissions.py
│   │   ├── serializers.py
│   │   ├── signals.py
│   │   ├── tasks.py
│   │   ├── urls.py
│   │   └── views.py
│   │
│   ├── courses/
│   │   ├── migrations/
│   │   ├── admin.py
│   │   ├── cache.py
│   │   ├── models.py
│   │   ├── permissions.py
│   │   ├── serializers.py
│   │   ├── tasks.py
│   │   ├── urls.py
│   │   └── views.py
│   │
│   ├── enrollments/
│   │   ├── migrations/
│   │   ├── admin.py
│   │   ├── models.py
│   │   ├── permissions.py
│   │   ├── serializers.py
│   │   ├── tasks.py
│   │   ├── urls.py
│   │   └── views.py
│   │
│   ├── assignments/
│   │   ├── migrations/
│   │   ├── api/
│   │   │   ├── permissions.py
│   │   │   ├── serializers.py
│   │   │   ├── urls.py
│   │   │   └── views.py
│   │   ├── management/
│   │   │   └── commands/
│   │   │       └── seed_demo_data.py
│   │   ├── admin.py
│   │   ├── models.py
│   │   └── tasks.py
│   │
│   └── notifications/
│       ├── migrations/
│       ├── admin.py
│       ├── models.py
│       ├── permissions.py
│       ├── serializers.py
│       ├── tasks.py
│       ├── urls.py
│       └── views.py
│
├── settings/
│   ├── __init__.py
│   ├── api.py
│   ├── asgi.py
│   ├── base.py
│   ├── celery.py
│   ├── conf.py
│   ├── pagination.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── docs/
│   └── schema.yaml
│
├── locale/
│   ├── kk/
│   └── ru/
│
├── templates/
│   └── admin/
│
├── requirements/
│   ├── base.txt
│   └── dev.txt
│
├── manage.py
└── README.md
```

*The structure above describes the intended project organization. Additional migrations, templates, and configuration files may exist.*

---

## Application Modules

### 1. Accounts

Responsible for user identity, authentication, and profiles.

**Models:**
- `User`
- `StudentProfile`
- `TeacherProfile`

The custom User model extends Django's `AbstractUser` and adds:

- `role`
- `preferred_language`

Student profiles contain student identification, faculty, and year of study.

Teacher profiles contain department and position information.

### 2. Courses

Responsible for academic course information and learning materials.

**Models:**
- `CourseCategory`
- `Course`
- `CourseMaterial`

Courses contain:
- Course code.
- Title and description.
- Teacher.
- Category.
- Credits.
- Semester.
- Status.
- End date.

Course status values:

- `ACTIVE`
- `INACTIVE`
- `DRAFT`

Course categories and course information support English, Russian, and Kazakh translations.

### 3. Enrollments

Responsible for connecting students with courses.

**Models:**
- `Group`
- `Enrollment`
- `Schedule`

Enrollment statuses:

- `pending`
- `approved`
- `rejected`
- `cancelled`

A database uniqueness constraint prevents a student from enrolling in the same course more than once.

### 4. Assignments

Responsible for coursework and student assessment.

**Models:**
- `Assignment`
- `Submission`
- `SubmissionFile`
- `Grade`

Submission statuses:

- `DRAFT`
- `SUBMITTED`
- `LATE`

Important relationships:

- An assignment belongs to a course.
- A submission belongs to an assignment and a student profile.
- A submission can contain multiple uploaded files.
- A grade belongs to one submission.
- A grade records the teacher who evaluated the submission.

A unique constraint prevents multiple submissions by the same student for the same assignment.

### 5. Notifications

Responsible for announcements and user notifications.

**Models:**
- `Announcement`
- `Notification`

Notification delivery statuses:

- `pending`
- `sending`
- `sent`
- `failed`

Notifications can be associated with announcements and delivered asynchronously through email.

---

## User Roles and Permissions

The system uses role-based permissions combined with object-level access checks.

| Operation | Student | Teacher | Administrator |
|---|---|---|---|
| Browse active courses | Yes | Yes | Yes |
| Create courses | No | Yes | Yes |
| Modify own courses | No | Yes | Yes |
| Manage course categories | No | No | Yes |
| Request enrollment | Yes | No | Yes |
| View own submissions | Yes | Yes, for own courses | Yes |
| Submit assignments | Yes | No | No |
| Upload submission files | Yes, own submission | No | No |
| Grade submissions | No | Yes, for own courses | No |
| View grades | Own grades | Own courses | Yes |
| Manage announcements | No | Yes | Yes |
| Access administration | No | Depending on staff privileges | Yes |

The table summarizes intended application behavior. Django staff and superuser privileges may provide additional administrative access.

### Assignment Business Rules

The assignment API validates important relationships:

1. Only students can submit assignments.
2. A student must have an approved enrollment in the assignment's course.
3. A student cannot submit work on behalf of another student.
4. Students can only access their own submissions.
5. Students can only upload files to their own submissions.
6. Teachers can access submissions associated with their courses.
7. Teachers can grade submissions associated with their courses.
8. Administrators have the appropriate read and management access defined by the permission classes.

These rules are enforced by API permission classes and view-level validation, not merely by the frontend.

---

## Database Models

The main database relationships are:

```text
User
 ├── StudentProfile
 │    └── Submission
 │         ├── SubmissionFile
 │         └── Grade
 │
 ├── TeacherProfile
 │    └── Grade
 │
 ├── Enrollment
 │    └── Course
 │         ├── CourseMaterial
 │         ├── Schedule
 │         └── Assignment
 │              └── Submission
 │
 ├── Notification
 └── Announcement
      └── Notification
```

Additional relationships include:

- A Course belongs to a CourseCategory.
- A Course is assigned to a teacher.
- An Enrollment connects a User with a Course.
- An Assignment belongs to a Course.
- A Grade references a TeacherProfile.
- An Announcement references its creator.

Foreign-key constraints and unique constraints maintain database consistency.

---

## API Reference

The API is organized into five application modules.

**Current endpoint inventory:**

| Application | URL patterns | HTTP operations |
|---|---:|---:|
| Accounts | 12 | 25 |
| Courses | 11 | 23 |
| Enrollments | 6 | 18 |
| Notifications | 7 | 15 |
| Assignments | 8 | 24 |
| **Total** | **44** | **105** |

A URL pattern and an HTTP operation are not the same thing. A single resource URL can support GET, POST, PUT, PATCH, and DELETE operations.

### Accounts

Base path: `/api/accounts/`

| Endpoint | Purpose |
|---|---|
| `POST /register/` | Register an account |
| `POST /login/` | Authenticate |
| `POST /logout/` | Log out |
| `GET /me/` | Retrieve current user |
| `POST /password-reset/` | Request password reset |
| `POST /password-reset/confirm/` | Confirm password reset |
| `/users/` | User list and creation |
| `/users/{id}/` | User detail |
| `/students/` | Student profiles |
| `/students/{id}/` | Student profile detail |
| `/teachers/` | Teacher profiles |
| `/teachers/{id}/` | Teacher profile detail |

### Courses

Base path: `/api/`

| Resource | Endpoint |
|---|---|
| Course categories | `/categories/` |
| Courses | `/courses/` |
| Course materials | `/materials/` |

Course endpoints also provide custom operations such as:

- `/courses/my-courses/`
- `/courses/{id}/activate/`

The course API supports category, course, and material management.

### Enrollments

Base path: `/api/enrollments/`

| Resource | Endpoint |
|---|---|
| Groups | `/groups/` |
| Schedules | `/schedules/` |
| Enrollments | `/enrollments/` |

### Notifications

Base path: `/api/notifications/`

| Resource | Endpoint |
|---|---|
| Notifications | `/` |
| Announcements | `/announcements/` |

Custom notification operations:

- `POST /{id}/mark-read/`
- `POST /{id}/retry-delivery/`

Custom announcement operation:

- `POST /announcements/{id}/publish/`

### Assignments

Base path: `/api/assignments/`

| Resource | Endpoint |
|---|---|
| Assignments | `/` |
| Submissions | `/submissions/` |
| Submission files | `/submission-files/` |
| Grades | `/grades/` |

Each resource provides the standard ViewSet operations permitted by its permission class.

### API Utility Endpoints

| Endpoint | Purpose |
|---|---|
| `/api/schema/` | OpenAPI schema |
| `/api/docs/` | Swagger UI |
| `/api/redoc/` | ReDoc |
| `/api-auth/` | DRF browsable API authentication |
| `/admin/` | Django administration |

The API utility endpoints are not included in the application endpoint totals.

---

## Filtering, Search, and Pagination

The API uses Django Filter and Django REST Framework pagination.

### Filtering

List endpoints can expose filters through query parameters.

Examples:

```http
GET /api/courses/courses/?status=ACTIVE
GET /api/courses/courses/?category=1
GET /api/courses/courses/?teacher=2
GET /api/enrollments/enrollments/?status=approved
GET /api/assignments/?status=SUBMITTED
GET /api/assignments/?assignment=1
GET /api/notifications/?is_read=false
```

Available filters depend on the ViewSet.

Examples of configured filter fields:

| Resource | Filter fields |
|---|---|
| Courses | status, category, teacher, semester, code |
| Course categories | name |
| Groups | name, specialty |
| Schedules | course, day_of_week, classroom |
| Enrollments | student, course, status |
| Assignments | course, due_date, max_score |
| Submissions | assignment, student, status |
| Submission files | submission, filename |
| Grades | submission, graded_by, score |
| Notifications | recipient, announcement, is_read, delivery_status |
| Announcements | created_by, is_published |

### Search

Search fields configured in Django Admin allow administrators to locate records by relevant identifiers, names, titles, and related objects.

API filtering is provided through the configured filter backend. Dedicated DRF search behavior should be documented separately if enabled on individual ViewSets.

### Pagination

The shared pagination class is:

`settings/pagination.py`

Configuration:

- Default page size: 10 records.
- Query parameter: `page_size`.
- Maximum page size: 100 records.
- Pagination style: Page Number Pagination.

Examples:

```http
GET /api/courses/courses/?page=1
GET /api/courses/courses/?page=2
GET /api/courses/courses/?page=1&page_size=5
```

Typical paginated response:

```json
{
    "count": 24,
    "next": "http://127.0.0.1:8000/api/courses/courses/?page=2",
    "previous": null,
    "results": []
}
```

Pagination is configured globally for API endpoints, while individual ViewSets may override the shared class.

---

## Authentication

The project provides account endpoints for registration, login, logout, and current-user information.

Authentication and permissions are handled by Django and Django REST Framework.

The API also includes the DRF browsable API authentication routes:

`/api-auth/`

For protected API requests, use the authentication mechanism configured for the project.

---

## Internationalization

The system supports three languages:

| Language code | Language |
|---|---|
| `en` | English |
| `ru` | Russian |
| `kk` | Kazakh |

Each user has a `preferred_language` field.

`PreferredLanguageMiddleware` handles the preferred language for authenticated users.

Translatable content includes:

- Course category names and descriptions.
- Course titles and descriptions.
- Course material titles and descriptions.
- API messages.
- Assignment-related messages.
- Notification and background-task messages.

Translation files are stored under:

```text
locale/
├── kk/
└── ru/
```

Django translation commands:

```powershell
django-admin makemessages -l ru
django-admin makemessages -l kk
django-admin compilemessages
```

English is the default language.

---

## Caching and Rate Limiting

### Redis Cache

Redis is used as the Django cache backend.

The project caches user language preferences and course list responses.

Course list caching:
- Cache keys account for request parameters.
- Cached responses are reused for matching requests.
- Cache duration is 300 seconds.
- Responses expose an `X-Cache` header indicating `HIT` or `MISS`.

### Rate Limiting

Selected API operations use custom rate-limiting decorators.

Supported scopes include:

- `user`
- `ip`
- `user_or_ip`

Rate limits are applied to selected operations such as account-sensitive actions, course creation, and notification operations.

Limits depend on the individual endpoint configuration.

---

## Background Processing

Celery handles asynchronous operations that should not block API requests.

Redis acts as the message broker and result backend.

### On-demand Tasks

Examples include:

- Sending notification emails.
- Distributing announcements.
- Notifying teachers when courses are created.
- Notifying students about new course materials.
- Recalculating enrollment statistics.
- Processing enrollment status changes.
- Notifying students when grades are published.

### Periodic Tasks

Celery Beat schedules recurring operations.

| Task | Schedule |
|---|---|
| Notification maintenance | Every minute |
| Deactivate expired courses | Daily at midnight |
| Upcoming assignment deadline notifications | Every hour |

### Notification Delivery

Notification delivery tracks:

- Delivery status.
- Delivery attempts.
- Delivery start time.
- Next retry time.
- Delivery completion time.
- Last delivery error.

Failed deliveries can be retried automatically using exponential backoff.

---

## Django Administration

The project uses Django Unfold to provide an enhanced administrative interface.

The admin dashboard provides access to the registered application models.

Administrative functionality includes:

- User management.
- Student and teacher profiles.
- Course and category management.
- Enrollment and schedule management.
- Assignment and submission management.
- Submission file management.
- Grade management.
- Announcement and notification management.

The Assignments administration includes search, filters, related-object selection, read-only timestamp fields, and pagination.

Access the administration interface at:

`http://127.0.0.1:8000/admin/`

A Django superuser must be created before accessing the admin interface.

---

## Installation and Setup

### Requirements

- Python 3.12
- pip
- Docker
- Redis
- Git

### 1. Clone the repository

```powershell
git clone https://github.com/69icebaby/University-System.git
cd University-System
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
```

Activate it:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements/dev.txt
```

### 4. Start Redis

If using the existing Docker container:

```powershell
docker start university-redis
```

Verify that Redis is responding:

```powershell
docker exec university-redis redis-cli ping
```

Expected output:

```text
PONG
```

### 5. Apply database migrations

```powershell
python manage.py migrate
```

### 6. Create an administrator account

```powershell
python manage.py createsuperuser
```

Follow the prompts to create the administrator account.

### 7. Check the project

```powershell
python manage.py check
```

---

## Environment Configuration

The application reads configuration from environment variables.

| Variable | Purpose | Default |
|---|---|---|
| `DJANGO_SECRET_KEY` | Django secret key | Development fallback |
| `DJANGO_DEBUG` | Debug mode | `True` |
| `DJANGO_ALLOWED_HOSTS` | Allowed hosts | Empty |
| `REDIS_URL` | Redis connection URL | `redis://127.0.0.1:6379` |
| `CELERY_BROKER_URL` | Celery broker | Redis database 1 |
| `CELERY_RESULT_BACKEND` | Celery result backend | Redis database 2 |
| `EMAIL_BACKEND` | Email backend | Console backend |
| `DEFAULT_FROM_EMAIL` | Sender email address | `notifications@university.local` |

The default email backend prints outgoing email messages to the console. This is useful during development and does not require an external email provider.

For production, configure a secure secret key, appropriate allowed hosts, a production database, and a real email backend.

---

## Demo Data

The project includes a management command for generating a consistent demonstration dataset.

Run:

```powershell
python manage.py seed_demo_data
```

The command resets application data and recreates the demo dataset.

It preserves existing superuser accounts.

The dataset includes:

| Model | Expected records |
|---|---:|
| Users | 11, including one preserved superuser |
| Student profiles | 7 |
| Teacher profiles | 3 |
| Course categories | 4 |
| Courses | 8 |
| Course materials | 16 |
| Groups | 5 |
| Enrollments | 40 |
| Schedules | 16 |
| Assignments | 12 |
| Submissions | 18 |
| Submission files | 8 |
| Grades | Up to 10 |
| Announcements | 4 |
| Notifications | 20 |

The command generates relationships between the records, including approved student enrollments for assignment submissions.

Generated timestamps are distributed across approximately the previous 30 days.

### Demo Accounts

All generated demo accounts use:

```text
Password: Demo12345!
```

Example usernames:

```text
teacher1
teacher2
teacher3

student1
student2
student3
student4
student5
student6
student7
```

The existing superuser account is preserved and retains its original credentials.

**Warning:** `seed_demo_data` is destructive. It removes existing non-superuser accounts and application records before rebuilding the demo dataset. Back up any data you need before running it.

Use the demo accounts only in a development environment.

---

## Running the Application

Start each process in a separate terminal.

### Django Development Server

```powershell
python manage.py runserver
```

Application:

`http://127.0.0.1:8000/`

### Celery Worker

```powershell
celery -A settings worker -l info
```

### Celery Beat

```powershell
celery -A settings beat -l info
```

Redis must be running for caching and background processing.

---

## API Documentation

The project uses drf-spectacular to generate an OpenAPI schema.

### Generate the schema

```powershell
python manage.py spectacular --file docs/schema.yaml
```

### Available documentation interfaces

| URL | Description |
|---|---|
| `/api/schema/` | OpenAPI schema |
| `/api/docs/` | Swagger UI |
| `/api/redoc/` | ReDoc |

Swagger UI provides an interactive interface for exploring API operations and sending requests.

The generated schema can also be used by external API tools and clients.

---

## Testing and Validation

Run the Django system checks:

```powershell
python manage.py check
```

Run the test suite:

```powershell
python manage.py test
```

Check whether migrations are missing:

```powershell
python manage.py makemigrations --check --dry-run
```

Generate the API schema:

```powershell
python manage.py spectacular --file docs/schema.yaml
```

The schema generation command should complete without errors or warnings.

For manual testing, verify:

- Registration and authentication.
- Role-based access restrictions.
- Course creation and visibility.
- Enrollment creation and status changes.
- Assignment submission ownership.
- Approved-enrollment validation.
- Submission file uploads.
- Grade creation and visibility.
- Notification delivery and retries.
- Filtering and pagination.
- Language selection.
- Redis caching.
- Celery task execution.

---

## Example API Requests

### List courses

```http
GET /api/courses/courses/
```

### Filter active courses

```http
GET /api/courses/courses/?status=ACTIVE
```

### Retrieve the current user

```http
GET /api/accounts/me/
```

### List enrollments

```http
GET /api/enrollments/enrollments/
```

### List assignments

```http
GET /api/assignments/
```

### List submissions

```http
GET /api/assignments/submissions/
```

### List grades

```http
GET /api/assignments/grades/
```

### Retrieve notifications

```http
GET /api/notifications/
```

### Mark a notification as read

```http
POST /api/notifications/{id}/mark-read/
```

### Publish an announcement

```http
POST /api/notifications/announcements/{id}/publish/
```

Refer to Swagger UI for the exact request schemas, required fields, response formats, and available operations.

---

## Project Notes

- The application uses a custom User model.
- Redis is required for the configured cache backend.
- Celery workers are required for asynchronous task execution.
- Celery Beat is required for periodic task scheduling.
- API permissions are enforced on the backend.
- Database constraints protect important relationships.
- Demo data generation is intended for development and testing.
- The OpenAPI schema should be regenerated after significant API changes.