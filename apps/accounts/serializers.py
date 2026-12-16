from .models import StudentProfile, User

ROLE_LABELS = {
    "en": {"student": "Student", "teacher": "Teacher", "admin": "Administrator"},
    "ru": {"student": "Студент", "teacher": "Преподаватель", "admin": "Администратор"},
    "kk": {"student": "Студент", "teacher": "Оқытушы", "admin": "Әкімші"},
}


def user_data(user):
    labels = ROLE_LABELS.get(user.preferred_language, ROLE_LABELS["en"])
    return {
        "id": user.pk,
        "username": user.username,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "role": user.role,
        "role_label": labels[user.role],
        "preferred_language": user.preferred_language,
        "is_active": user.is_active,
        "date_joined": user.date_joined.isoformat(),
    }


def student_data(profile):
    return {"id": profile.pk, "user": profile.user_id, "student_id": profile.student_id,
            "faculty": profile.faculty, "year_of_study": profile.year_of_study}


def teacher_data(profile):
    return {"id": profile.pk, "user": profile.user_id, "department": profile.department,
            "position": profile.position}


def validate_user(data, *, creating=False, admin=False, superuser=False, instance=None):
    errors, values = {}, {}
    for field, required, maximum in (("username", True, 150), ("email", False, 254),
                                     ("first_name", False, 150), ("last_name", False, 150)):
        if field not in data:
            if creating and required:
                errors[field] = "This field is required."
            continue
        value = str(data[field]).strip()
        if required and not value:
            errors[field] = "This field is required."
        elif len(value) > maximum:
            errors[field] = f"Maximum length is {maximum}."
        else:
            values[field] = value
    if "username" in values and User.objects.exclude(pk=getattr(instance, "pk", None)).filter(username__iexact=values["username"]).exists():
        errors["username"] = "This username is already in use."
    if "email" in values and values["email"] and User.objects.exclude(pk=getattr(instance, "pk", None)).filter(email__iexact=values["email"]).exists():
        errors["email"] = "This email is already in use."
    if "preferred_language" in data:
        value = data["preferred_language"]
        if value not in User.Language.values:
            errors["preferred_language"] = "Choose en, ru or kk."
        else:
            values["preferred_language"] = value
    if admin and "role" in data:
        value = data["role"]
        if value not in User.Role.values:
            errors["role"] = "Choose student, teacher or admin."
        elif value == User.Role.ADMIN and not superuser:
            errors["role"] = "Only a superuser can grant the admin role."
        else:
            values["role"] = value
    if admin and "is_active" in data:
        if not isinstance(data["is_active"], bool):
            errors["is_active"] = "Use true or false."
        else:
            values["is_active"] = data["is_active"]
    if errors:
        raise ValueError(errors)
    return values


def validate_student(data, *, instance=None):
    errors, values = {}, {}
    for field in ("student_id", "faculty"):
        value = str(data.get(field, "")).strip()
        if not value:
            errors[field] = "This field is required."
        else:
            values[field] = value
    if "student_id" in values:
        query = StudentProfile.objects.exclude(pk=getattr(instance, "pk", None))
        if query.filter(student_id=values["student_id"]).exists():
            errors["student_id"] = "This student ID is already in use."
    try:
        values["year_of_study"] = int(data["year_of_study"])
        if values["year_of_study"] < 1:
            errors["year_of_study"] = "Must be at least 1."
    except (KeyError, TypeError, ValueError):
        errors["year_of_study"] = "Enter a valid year."
    if errors:
        raise ValueError(errors)
    return values


def validate_teacher(data):
    values = {field: str(data.get(field, "")).strip() for field in ("department", "position")}
    errors = {field: "This field is required." for field, value in values.items() if not value}
    if errors:
        raise ValueError(errors)
    return values
