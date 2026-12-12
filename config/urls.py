from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView
from parking.views import (
    check_password_reset_email,
    change_password,
    parking_list_page,
    admin_statistics_page,
    AdminStatisticsDataView,
)

urlpatterns = [
    path(
        "",
        TemplateView.as_view(template_name="parking/home.html"),
        name="home",
    ),

    path(
        "login/",
        TemplateView.as_view(template_name="parking/login.html"),
        name="login",
    ),

    path(
        "register/",
        TemplateView.as_view(template_name="parking/register.html"),
        name="register",
    ),

    path(
        "reservations/",
        TemplateView.as_view(template_name="parking/reservations.html"),
        name="reservations",
    ),

    path(
        "dashboard/",
        TemplateView.as_view(template_name="parking/dashboard.html"),
        name="dashboard",
    ),

    path(
        "parking/",
        parking_list_page,
        name="parking-list",
    ),

    path(
        "payments/",
        TemplateView.as_view(template_name="parking/payments.html"),
        name="payments",
    ),

    path(
        "profile/",
        TemplateView.as_view(template_name="parking/profile.html"),
        name="profile",
    ),

    path(
        "forgot-password/check-email/",
        check_password_reset_email,
        name="password_reset_check_email",
    ),

    path(
        "forgot-password/change-password/",
        change_password,
        name="password_reset_change",
    ),

    path(
        "admin-dashboard/",
        TemplateView.as_view(template_name="parking/admin/dashboard.html"),
        name="admin-dashboard",
    ),

    path(
        "admin-dashboard/parking-lots/",
        TemplateView.as_view(template_name="parking/admin/parking-lots.html"),
        name="admin-parking-lots",
    ),

    path(
        "admin-dashboard/parking-spaces/",
        TemplateView.as_view(template_name="parking/admin/parking-spaces.html"),
        name="admin-parking-spaces",
    ),

    path(
        "admin-dashboard/reservations/",
        TemplateView.as_view(template_name="parking/admin/reservations.html"),
        name="admin-reservations",
    ),

    path(
        "admin-dashboard/payments/",
        TemplateView.as_view(template_name="parking/admin/payments.html"),
        name="admin-payments",
    ),
    
    path(
        "admin-dashboard/users/",
        TemplateView.as_view(template_name="parking/admin/users.html"),
        name="admin-users",
    ),

    path(
        "admin/statistics/",
        admin_statistics_page,
        name="admin-statistics",
    ),

    path(
        "admin/statistics/data/",
        AdminStatisticsDataView.as_view(),
        name="admin-statistics-data",
    ),

    path('admin/', admin.site.urls),
    path("api/", include("parking.urls")),
]
