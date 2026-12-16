class AccountPermissions:
    PUBLIC_ACTIONS = {"register", "login", "request_password_reset", "confirm_password_reset"}

    def has_permission(self, request, action):
        if action in self.PUBLIC_ACTIONS:
            return True
        user = request.user
        if not user.is_authenticated or not user.is_active:
            return False
        if user.is_superuser or user.role == "admin":
            return True
        if action in {"me", "update_me", "logout", "student_profile", "teacher_profile"}:
            return True
        if action == "list_students":
            return user.role in {"teacher", "student"}
        if action == "retrieve_student":
            return user.role in {"teacher", "student"}
        if action == "list_teachers":
            return user.role == "teacher"
        return False

    def has_object_permission(self, request, action, obj):
        user = request.user
        if user.is_superuser or user.role == "admin":
            return True
        if action == "retrieve_student" and user.role == "teacher":
            return obj.user.enrollments.filter(course__teacher=user).exists()
        owner = getattr(obj, "user", obj)
        if action in {"me", "retrieve_user", "update_me", "student_profile", "teacher_profile", "retrieve_student"}:
            return getattr(owner, "pk", None) == user.pk
        return action in {"list_students", "list_teachers"} and user.role == "teacher"
