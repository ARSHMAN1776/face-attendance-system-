"""attendance_system_facial_recognition URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/2.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path
from recognition import views as recog_views
from users import views as users_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", recog_views.home, name="home"),
    path("dashboard/", recog_views.dashboard, name="dashboard"),
    path("train/", recog_views.train, name="train"),
    path("add_photos/", recog_views.add_photos, name="add-photos"),
    path(
        "login/",
        auth_views.LoginView.as_view(template_name="users/login.html"),
        name="login",
    ),
    path(
        "logout/",
        auth_views.LogoutView.as_view(template_name="recognition/home.html"),
        name="logout",
    ),
    path("register/", users_views.register, name="register"),
    path(
        "mark_your_attendance/",
        recog_views.mark_your_attendance,
        name="mark-your-attendance",
    ),
    path(
        "mark_your_attendance_out/",
        recog_views.mark_your_attendance_out,
        name="mark-your-attendance-out",
    ),
    path(
        "view_attendance_home/",
        recog_views.view_attendance_home,
        name="view-attendance-home",
    ),
    path(
        "view_attendance_date/",
        recog_views.view_attendance_date,
        name="view-attendance-date",
    ),
    path(
        "view_attendance_employee/",
        recog_views.view_attendance_employee,
        name="view-attendance-employee",
    ),
    path(
        "view_attendance_month/",
        recog_views.view_attendance_month,
        name="view-attendance-month",
    ),
    path(
        "view_my_attendance/",
        recog_views.view_my_attendance_employee_login,
        name="view-my-attendance-employee-login",
    ),
    path(
        "my_monthly_performance/",
        recog_views.my_monthly_performance,
        name="my-monthly-performance",
    ),
    path("not_authorised/", recog_views.not_authorised, name="not-authorised"),
    path("grant_override/", recog_views.grant_attendance_override, name="grant-override"),
    path("apply_leave/", recog_views.apply_leave, name="apply-leave"),
    path("view_leave_requests/", recog_views.view_leave_requests, name="view-leave-requests"),
    path("approve_leave/<int:leave_id>/", recog_views.approve_leave, name="approve-leave"),
    path("reject_leave/<int:leave_id>/", recog_views.reject_leave, name="reject-leave"),
    # ── Browser-based face API ──────────────────────────────────────────────
    path("api/capture_frame/", recog_views.capture_frame_api, name="api-capture-frame"),
    path("api/scan_attendance/", recog_views.scan_attendance_api, name="api-scan-attendance"),
    path("api/delete_face_data/", recog_views.delete_face_data_api, name="api-delete-face-data"),
    path("api/train_status/", recog_views.train_status_api, name="api-train-status"),
]
