from django.urls import include, path

from api import views_system

urlpatterns = [
    path("", views_system.root),
    path("health", views_system.health),
    path("api/v1/", include("api.urls")),
]
