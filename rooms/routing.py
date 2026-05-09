from __future__ import annotations

from django.urls import path

from . import consumers

websocket_urlpatterns = [
    path("ws/rooms/<int:room_id>/chat/", consumers.ChatConsumer.as_asgi()),
    path("ws/rooms/<int:room_id>/notes/", consumers.NotesConsumer.as_asgi()),
    path("ws/rooms/<int:room_id>/pomodoro/", consumers.PomodoroConsumer.as_asgi()),
]

