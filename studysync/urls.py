from __future__ import annotations

from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from rooms import views as room_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", room_views.home, name="home"),
    path("accounts/login/", auth_views.LoginView.as_view(template_name="accounts/login.html"), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("profile/", include("accounts.urls")),
    path("rooms/", include("rooms.urls")),
]

