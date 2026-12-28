"""Django URL configuration."""

from django.contrib import admin
from django.urls import include, path
from config.views import db_check, health, index

urlpatterns = [
    path("", index),
    path("health/", health),
    path("db-check/", db_check),
    path("admin/", admin.site.urls),
    path("api/", include("attendance.urls")),
    path("api/", include("employees.urls")),
]
