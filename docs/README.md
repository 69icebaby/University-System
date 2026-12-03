University Management System — Courses API

Overview

The Courses application manages university courses, course categories and learning materials.

API Documentation

* Swagger UI: /api/docs/
* ReDoc: /api/redoc/
* OpenAPI Schema: /api/schema/

Main Endpoints

Method	Endpoint	Description
GET	/api/courses/	List courses
POST	/api/courses/	Create a course
GET	/api/courses/{id}/	Retrieve a course
PUT / PATCH	/api/courses/{id}/	Update a course
DELETE	/api/courses/{id}/	Delete a course
GET	/api/courses/my-courses/	View user’s courses
POST	/api/courses/{id}/activate/	Activate a course
POST	/api/courses/{id}/deactivate/	Deactivate a course
GET	/api/courses/{id}/materials/	View course materials

Full CRUD operations are also available for course categories and course materials.

Authentication and Permissions

The API supports Basic Authentication for local testing and custom role-based permissions for administrators, teachers and students.

Translations

Supported languages:

* English (en)
* Russian (ru)
* Kazakh (kk)

Use the Accept-Language header to select a language.

Redis

Redis is used for caching and custom rate limiting. Cached list responses include an X-Cache header with HIT or MISS.

Celery

* Notify teachers when courses are created.
* Notify enrolled students when new materials are added.
* Automatically deactivate expired courses.

HTTP Status Codes

* 200 — OK
* 201 — Created
* 204 — No Content
* 400 — Bad Request
* 401 — Unauthorized
* 403 — Forbidden
* 404 — Not Found
* 429 — Too Many Requests

Postman

Import university-system.postman_collection.json into Postman.

Set the baseUrl variable to http://127.0.0.1:8000 and provide local authentication credentials.