from __future__ import annotations

from django.urls import path

from . import views

app_name = "rooms"

urlpatterns = [
    path("", views.browse, name="browse"),
    path("create/", views.create_room, name="create"),
    path("<int:room_id>/", views.room, name="room"),
    path("<int:room_id>/pdf-notes/", views.generate_pdf_notes, name="pdf_notes"),
    path("<int:room_id>/end/", views.end_session, name="end_session"),
    path("<int:room_id>/summary/", views.session_summary, name="summary"),
    path("<int:room_id>/summary/download/", views.download_summary, name="download_summary"),
]
