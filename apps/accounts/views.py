import hashlib
import json
import secrets

from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils.crypto import constant_time_compare

from .models import StudentProfile, TeacherProfile
from .permissions import AccountPermissions
from .rate_limit import rate_limit
from .serializers import (student_data, teacher_data, user_data, validate_student,
                          validate_teacher, validate_user)
from .tasks import send_password_reset_code, send_welcome_message

User = get_user_model()
permissions = AccountPermissions()
MESSAGES = {
    "en": {"denied": "Permission denied.",
            "welcome": "Account created.",
            "method": "Method not allowed.",
            "json": "Request body must be a JSON object.",
            "invalid": "Invalid input.",
            "required": "This field is required.",
            "credentials": "Invalid credentials.",
            "reset_sent": "If the account exists, a reset code has been sent.",
            "reset_invalid": "Invalid or expired reset code.",
            "password_changed": "Password changed.",
            "profile_mismatch": "Profile type does not match the account role.",
            "profile_exists": "Profile already exists.",    
            "profile_required": "Valid profile data and user are required."
           },
    "ru": {"denied": "Недостаточно прав.",
            "welcome": "Учётная запись создана.",
            "method": "Метод не разрешён.",
            "json": "Тело запроса должно быть JSON-объектом.",
            "invalid": "Неверные данные.",
            "required": "Это поле обязательно.",
            "credentials": "Неверные учётные данные.",
            "reset_sent": "Если учётная запись существует, код сброса был отправлен.",
            "reset_invalid": "Неверный или просроченный код сброса.",
            "password_changed": "Пароль изменён.",
            "profile_mismatch": "Тип профиля не соответствует роли учётной записи.",
            "profile_exists": "Профиль уже существует.",
            "profile_required": "Требуются действительные данные профиля и пользователь."
             },
    "kk": {"denied": "Рұқсат жоқ.",
            "welcome": "Тіркелгі жасалды.",
            "method": "Әдіс рұқсат етілмеген.",
            "json": "Сұрау денесі JSON объектісі болуы керек.",
            "invalid": "Жарамсыз енгізу.",
            "required": "Бұл өріс міндетті.",
            "credentials": "Жарамсыз тіркелгі деректері.",
            "reset_sent": "Егер тіркелгі бар болса, қалпына келтіру коды жіберілді.",
            "reset_invalid": "Жарамсыз немесе мерзімі өткен қалпына келтіру коды.",
            "password_changed": "Құпия сөз өзгертілді.",    
            "profile_mismatch": "Профиль түрі тіркелгі рөліне сәйкес келмейді.",
            "profile_exists": "Профиль бұрыннан бар.",
            "profile_required": "Дұрыс профиль деректері мен пайдаланушы қажет."
             },
}


def _language(request):
    return getattr(request, "LANGUAGE_CODE", "en").split("-")[0]


def _message(request, key):
    return MESSAGES.get(_language(request), MESSAGES["en"])[key]


def _body(request):
    try:
        value = json.loads(request.body or b"{}")
        if not isinstance(value, dict):
            raise ValueError
        return value
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError):
        raise ValueError({"detail": "Request body must be a JSON object."})


def _error(exc):
    return JsonResponse({"errors": exc.args[0] if exc.args else {"detail": "Invalid input."}}, status=400)


def _allowed(request, action, obj=None):
    return permissions.has_permission(request, action) and (
        obj is None or permissions.has_object_permission(request, action, obj))


def _token_key(token):
    return "auth:token:" + hashlib.sha256(token.encode()).hexdigest()


@rate_limit(scope="ip", limit=8, period="minute")
def register(request):
    if request.method != "POST":
        return JsonResponse({"detail": _message(request, "method")}, status=405)
    try:
        data = _body(request)
        values = validate_user(data, creating=True)
        password = data.get("password", "")
        if not password:
            return JsonResponse({"errors": {"password": "This field is required."}}, status=400)
        validate_password(password, User(username=values["username"], email=values.get("email", "")))
        user = User.objects.create_user(**values, password=password, role=User.Role.STUDENT)
    except ValueError as exc:
        return _error(exc)
    except ValidationError as exc:
        return JsonResponse({"errors": {"password": exc.messages}}, status=400)
    send_welcome_message.delay(user.pk)
    return JsonResponse({"user": user_data(user), "detail": _message(request, "welcome")}, status=201)


@rate_limit(scope="ip", limit=10, period="minute")
def login_view(request):
    if request.method != "POST":
        return JsonResponse({"detail": "Method not allowed."}, status=405)
    try:
        data = _body(request)
    except ValueError as exc:
        return _error(exc)
    user = authenticate(request, username=data.get("username", ""), password=data.get("password", ""))
    if user is None or not user.is_active:
        return JsonResponse({"detail": "Invalid credentials."}, status=401)
    login(request, user)
    token = secrets.token_urlsafe(32)
    cache.set(_token_key(token), user.pk, timeout=12 * 60 * 60)
    return JsonResponse({"token": token, "user": user_data(user)})


@rate_limit(scope="user_or_ip", limit=30, period="minute")
def logout_view(request):
    if request.method != "POST":
        return JsonResponse({"detail": "Method not allowed."}, status=405)
    if not _allowed(request, "logout"):
        return JsonResponse({"detail": _message(request, "denied")}, status=403)
    auth = request.META.get("HTTP_AUTHORIZATION", "")
    if auth.startswith("Bearer "):
        cache.delete(_token_key(auth[7:].strip()))
    logout(request)
    return HttpResponse(status=204)


@rate_limit(scope="user_or_ip", limit=120, period="minute")
def me(request):
    if request.method not in {"GET", "PATCH"}:
        return JsonResponse({"detail": "Method not allowed."}, status=405)
    action = "me" if request.method == "GET" else "update_me"
    if not _allowed(request, action, request.user):
        return JsonResponse({"detail": _message(request, "denied")}, status=403)
    if request.method == "GET":
        return JsonResponse(user_data(request.user))
    try:
        values = validate_user(_body(request), instance=request.user)
    except ValueError as exc:
        return _error(exc)
    for field, value in values.items():
        setattr(request.user, field, value)
    if values:
        request.user.save(update_fields=list(values))
    if "preferred_language" in values:
        cache.set(f"user:{request.user.pk}:preferred_language", values["preferred_language"], 3600)
    return JsonResponse(user_data(request.user))


@rate_limit(scope="ip", limit=5, period="minute")
def password_reset(request):
    if request.method != "POST":
        return JsonResponse({"detail": "Method not allowed."}, status=405)
    try:
        email = str(_body(request).get("email", "")).strip()
    except ValueError as exc:
        return _error(exc)
    user = User.objects.filter(email__iexact=email, is_active=True).first()
    if user and email:
        code = f"{secrets.randbelow(1_000_000):06d}"
        cache.set(f"auth:reset:{user.pk}", hashlib.sha256(code.encode()).hexdigest(), timeout=600)
        cache.delete(f"auth:reset-attempts:{user.pk}")
        send_password_reset_code.delay(email, code, user.preferred_language)
    return JsonResponse({"detail": "If the account exists, a reset code has been sent."}, status=202)


@rate_limit(scope="ip", limit=10, period="minute")
def password_reset_confirm(request):
    if request.method != "POST":
        return JsonResponse({"detail": "Method not allowed."}, status=405)
    try:
        data = _body(request)
    except ValueError as exc:
        return _error(exc)
    user = User.objects.filter(email__iexact=str(data.get("email", "")).strip(), is_active=True).first()
    code, password = str(data.get("code", "")), data.get("password", "")
    if not user:
        return JsonResponse({"detail": "Invalid or expired reset code."}, status=400)
    attempt_key = f"auth:reset-attempts:{user.pk}"
    attempts = cache.get(attempt_key, 0)
    if attempts >= 5:
        cache.delete(f"auth:reset:{user.pk}")
        return JsonResponse({"detail": "Invalid or expired reset code."}, status=400)
    expected = cache.get(f"auth:reset:{user.pk}", "")
    supplied = hashlib.sha256(code.encode()).hexdigest()
    if not code or not constant_time_compare(expected, supplied):
        if attempts == 0:
            cache.set(attempt_key, 1, timeout=600)
        else:
            cache.incr(attempt_key)
        return JsonResponse({"detail": "Invalid or expired reset code."}, status=400)
    try:
        validate_password(password, user)
    except ValidationError as exc:
        return JsonResponse({"errors": {"password": exc.messages}}, status=400)
    user.set_password(password)
    user.save(update_fields=["password"])
    cache.delete(f"auth:reset:{user.pk}")
    cache.delete(attempt_key)
    return JsonResponse({"detail": "Password changed."})


@rate_limit(scope="user", limit=120, period="minute")
def users(request, pk=None):
    action = {"GET": "list_users" if pk is None else "retrieve_user", "POST": "create_user",
              "PATCH": "update_user", "PUT": "update_user", "DELETE": "delete_user"}.get(request.method)
    if action is None or (pk is None and request.method not in {"GET", "POST"}) or (pk is not None and request.method == "POST"):
        return JsonResponse({"detail": "Method not allowed."}, status=405)
    if not _allowed(request, action):
        return JsonResponse({"detail": _message(request, "denied")}, status=403)
    if pk is None and request.method == "GET":
        return JsonResponse([user_data(user) for user in User.objects.order_by("id")], safe=False)
    obj = get_object_or_404(User, pk=pk) if pk else None
    if obj and not _allowed(request, action, obj):
        return JsonResponse({"detail": _message(request, "denied")}, status=403)
    if request.method == "GET":
        return JsonResponse(user_data(obj))
    if request.method == "DELETE":
        obj.delete()
        return HttpResponse(status=204)
    try:
        data = _body(request)
        values = validate_user(data, creating=obj is None, admin=True,
                               superuser=request.user.is_superuser, instance=obj)
        if obj is None:
            password = data.get("password", "")
            if not password:
                return JsonResponse({"errors": {"password": "This field is required."}}, status=400)
            validate_password(password)
            obj = User.objects.create_user(**values, password=password)
        else:
            for field, value in values.items():
                setattr(obj, field, value)
            if values:
                obj.save(update_fields=list(values))
                if "preferred_language" in values:
                    cache.set(f"user:{obj.pk}:preferred_language", values["preferred_language"], 3600)
    except ValueError as exc:
        return _error(exc)
    except ValidationError as exc:
        return JsonResponse({"errors": {"password": exc.messages}}, status=400)
    return JsonResponse(user_data(obj), status=201 if action == "create_user" else 200)


def _profiles(request, kind, pk=None):
    if kind == "student":
        model, serializer, validator, role = StudentProfile, student_data, validate_student, User.Role.STUDENT
    else:
        model, serializer, validator, role = TeacherProfile, teacher_data, validate_teacher, User.Role.TEACHER
    if pk and request.method == "GET" and kind == "student":
        action = "retrieve_student"
    else:
        action = f"{kind}_profile" if pk or request.method != "GET" else f"list_{kind}s"
    if (request.method not in {"GET", "POST", "PUT", "PATCH", "DELETE"}
            or (pk is None and request.method not in {"GET", "POST"})
            or (pk is not None and request.method == "POST")):
        return JsonResponse({"detail": "Method not allowed."}, status=405)
    if not _allowed(request, action):
        return JsonResponse({"detail": _message(request, "denied")}, status=403)
    if pk:
        obj = get_object_or_404(model.objects.select_related("user"), pk=pk)
        if not _allowed(request, action, obj):
            return JsonResponse({"detail": _message(request, "denied")}, status=403)
        if request.method == "GET":
            return JsonResponse(serializer(obj))
        if request.method == "DELETE":
            obj.delete()
            return HttpResponse(status=204)
        try:
            data = _body(request)
            values = validator(data, instance=obj) if kind == "student" else validator(data)
        except ValueError as exc:
            return _error(exc)
        for field, value in values.items():
            setattr(obj, field, value)
        obj.save()
        return JsonResponse(serializer(obj))
    if request.method == "GET":
        qs = model.objects.select_related("user")
        if request.user.role == "student":
            qs = qs.filter(user=request.user)
        elif request.user.role == "teacher" and kind == "student":
            qs = qs.filter(user__enrollments__course__teacher=request.user).distinct()
        elif request.user.role == "teacher" and kind == "teacher":
            qs = qs.filter(user=request.user)
        return JsonResponse([serializer(profile) for profile in qs], safe=False)
    try:
        data = _body(request)
        values = validator(data)
        if request.user.is_superuser or request.user.role == "admin":
            user = get_object_or_404(User, pk=int(data["user"]))
        else:
            user = request.user
            if user.role != role:
                return JsonResponse({"detail": _message(request, "denied")}, status=403)
        if user.role != role:
            return JsonResponse({"detail": _message(request, "profile_mismatch")}, status=400)
        obj, created = model.objects.get_or_create(user=user, defaults=values)
        if not created:
            return JsonResponse({"detail": _message(request, "profile_exists")}, status=409)
    except (ValueError, KeyError, TypeError):
        return JsonResponse({"detail": _message(request, "profile_required")}, status=400)
    return JsonResponse(serializer(obj), status=201)


@rate_limit(scope="user_or_ip", limit=120, period="minute")
def student_profiles(request, pk=None):
    return _profiles(request, "student", pk)


@rate_limit(scope="user_or_ip", limit=120, period="minute")
def teacher_profiles(request, pk=None):
    return _profiles(request, "teacher", pk)
@rate_limit(scope="user_or_ip", limit=120, period="minute")
def teacher_profiles(request, pk=None):
    return _profiles(request, "teacher", pk)
