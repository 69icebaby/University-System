from django.urls import path

from . import views

urlpatterns = [
    path("register/", views.register, name="account-register"),
    path("login/", views.login_view, name="account-login"),
    path("logout/", views.logout_view, name="account-logout"),
    path("me/", views.me, name="account-me"),
    path("password-reset/", views.password_reset, name="password-reset-request"),
    path("password-reset/confirm/", views.password_reset_confirm, name="password-reset-confirm"),
    path("users/", views.users, name="user-list-create"),
    path("users/<int:pk>/", views.users, name="user-detail"),
    path("students/", views.student_profiles, name="student-profile-list-create"),
    path("students/<int:pk>/", views.student_profiles, name="student-profile-detail"),
    path("teachers/", views.teacher_profiles, name="teacher-profile-list-create"),
    path("teachers/<int:pk>/", views.teacher_profiles, name="teacher-profile-detail"),
]
