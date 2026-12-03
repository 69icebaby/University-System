from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsStaffOrReadOnly(BasePermission):
    """Авторизованным пользователям разрешено чтение, изменение — только staff/admin."""

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user.is_staff or request.user.is_superuser)


class IsEnrollmentOwnerOrStaff(BasePermission):
    """Доступ к записи Enrollment: владелец (obj.student) или staff/admin."""

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if request.user.is_staff or request.user.is_superuser:
            return True
        return getattr(obj, "student", None) == request.user


class CanCreateOrModifyEnrollment(BasePermission):
    """
    - Создание (POST): любой авторизованный пользователь (обычно студент записывает себя;
      менять статус на approved/rejected лучше через staff/admin или отдельный экшен).
    - Просмотр/редактирование/удаление конкретного объекта: владелец заявки или staff/admin.
    """

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj):
        if request.user.is_staff or request.user.is_superuser:
            return True
        if request.method in SAFE_METHODS:
            return obj.student == request.user
        # Студент может отменить свою заявку (например, перевести в cancelled) или удалить свою,
        # если это разрешено вашей логикой представлений
        return obj.student == request.user