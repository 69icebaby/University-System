from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

MESSAGES = {
    "en": {"welcome_subject": "Welcome to the university system", "welcome": "Your account is ready.",
           "reminder_subject": "Complete your profile", "reminder": "Complete your profile to use university services."},
    "ru": {"welcome_subject": "Добро пожаловать в университетскую систему", "welcome": "Ваша учётная запись готова.",
           "reminder_subject": "Заполните профиль", "reminder": "Заполните профиль, чтобы пользоваться сервисами университета."},
    "kk": {"welcome_subject": "Университет жүйесіне қош келдіңіз", "welcome": "Тіркелгіңіз дайын.",
           "reminder_subject": "Профиліңізді толтырыңыз", "reminder": "Университет қызметтерін пайдалану үшін профиліңізді толтырыңыз."},
}


@shared_task
def send_welcome_message(user_id):
    from apps.accounts.models import User
    from apps.notifications.models import Notification
    user = User.objects.get(pk=user_id)
    text = MESSAGES.get(user.preferred_language, MESSAGES["en"])
    Notification.objects.get_or_create(recipient=user, title=text["welcome_subject"], message=text["welcome"])
    if user.email:
        send_mail(text["welcome_subject"], text["welcome"], settings.DEFAULT_FROM_EMAIL, [user.email])
    return user.pk


@shared_task
def send_password_reset_code(email, code, language="en"):
    subjects = {"en": "Password reset code", "ru": "Код сброса пароля", "kk": "Құпиясөзді қалпына келтіру коды"}
    bodies = {
        "en": f"Your password reset code is {code}. It expires in 10 minutes.",
        "ru": f"Код сброса пароля: {code}. Срок действия — 10 минут.",
        "kk": f"Қалпына келтіру коды: {code}. Ол 10 минуттан кейін жарамсыз болады.",
    }
    send_mail(subjects.get(language, subjects["en"]), bodies.get(language, bodies["en"]),
              settings.DEFAULT_FROM_EMAIL, [email])
    return True


@shared_task
def remind_incomplete_profiles():
    """Daily reminder for active students/teachers who have not completed their profile."""
    from apps.accounts.models import User
    from apps.notifications.models import Notification
    day = timezone.localdate().isoformat()
    users = User.objects.filter(is_active=True, role__in=[User.Role.STUDENT, User.Role.TEACHER])
    sent = 0
    for user in users.iterator():
        relation = "student_profile" if user.role == User.Role.STUDENT else "teacher_profile"
        if getattr(user, relation, None) is not None:
            continue
        text = MESSAGES.get(user.preferred_language, MESSAGES["en"])
        _, created = Notification.objects.get_or_create(
            recipient=user, title=f"{text['reminder_subject']}:{day}", defaults={"message": text["reminder"]})
        sent += int(created)
    return sent
