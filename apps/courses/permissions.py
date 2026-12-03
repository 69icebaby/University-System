from rest_framework.permissions import BasePermission, SAFE_METHODS

def is_admin(user):
    return (
        user.is_authenticated 
        and (
            user.is_superuser
            or getattr(user, "role", None) == "admin"
        )
    )

class CourseCategoryPermission(BasePermission):
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return is_admin(request.user)

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return is_admin(request.user)


class CoursePermission(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return is_admin(user) or user.role == "teacher"

    def has_object_permission(self, request, view, obj):
        user = request.user

        if is_admin(user):
            return True
        
        if request.method in SAFE_METHODS:
            return (
                obj.status == "ACTIVE" or obj.teacher_id == user.id
            )
        
        return (
            user.role == "teacher" and obj.teacher_id == user.id
        )


class CourseMaterialPermission(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return is_admin(user) or user.role == "teacher"

    def has_object_permission(self, request, view, obj):
        user = request.user

        if is_admin(user):
            return True
        
        if request.method in SAFE_METHODS:
            return (
                obj.course.status == "ACTIVE" or obj.course.teacher_id == user.id
            )
        
        return (
            user.role == "teacher" and obj.course.teacher_id == user.id
        )