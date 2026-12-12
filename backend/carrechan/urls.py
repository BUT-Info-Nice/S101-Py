"""Routes du projet E.Carrechan."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("carrechan_api.urls")),
]
