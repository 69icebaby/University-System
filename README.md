# University Management System

Django REST API and administration panel for managing university accounts, courses, enrollments, assignments, and notifications.

## Requirements

- Python version compatible with the pinned packages in `requirements/base.txt`
- PowerShell on Windows (commands below use PowerShell syntax)
- A Redis-compatible server for cache and Celery features

The project uses SQLite by default for local development. Redis defaults to `redis://127.0.0.1:6379`.

## Set up the local environment

Run these commands from the project root, the directory containing `manage.py`:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements/dev.txt
```

If PowerShell blocks activation, use the virtual environment's Python directly instead:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements/dev.txt
```

## Configure local settings

The project has development defaults in `settings/conf.py`. You can override them in the current PowerShell session when needed:

```powershell
$env:DJANGO_DEBUG = "True"
$env:DJANGO_SECRET_KEY = "local-development-only-change-me"
$env:DJANGO_ALLOWED_HOSTS = "127.0.0.1,localhost"
$env:REDIS_URL = "redis://127.0.0.1:6379"
```

These values are for local development only. Do not commit real secrets or production credentials.

`REDIS_URL` is used for Django's cache. Celery uses Redis database 1 as its broker and database 2 as its result backend unless `CELERY_BROKER_URL` or `CELERY_RESULT_BACKEND` is set separately.

## Prepare the database

Start the Redis-compatible service, then run database migrations:

```powershell
python manage.py migrate
```

Create an administrator account for `/admin/`:

```powershell
python manage.py createsuperuser
```

Follow the prompts to set the account credentials. Local database records are stored in `db.sqlite3`.

## Run the web application

```powershell
python manage.py runserver
```

Open these local URLs:

- Admin panel: <http://127.0.0.1:8000/admin/>
- API documentation: <http://127.0.0.1:8000/api/docs/>
- OpenAPI schema: <http://127.0.0.1:8000/api/schema/>
- ReDoc: <http://127.0.0.1:8000/api/redoc/>

The admin panel uses Django Unfold. Sign in with the superuser created above.

## Run Celery workers

Keep the Redis service running. Open separate PowerShell windows in the project root, activate `.venv` in each, and run the worker:

```powershell
celery -A settings.celery:app worker --pool=solo --loglevel=info
```

In another PowerShell window, start the periodic task scheduler:

```powershell
celery -A settings.celery:app beat --loglevel=info
```

The worker processes queued background tasks. Celery Beat schedules the periodic tasks configured in `settings/base.py`.

## Check the Django configuration

```powershell
python manage.py check
```

If Django reports that it cannot connect to Redis, make sure the Redis-compatible service is running and that `REDIS_URL` points to it.
