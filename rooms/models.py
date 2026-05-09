from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils import timezone


class Room(models.Model):
    name = models.CharField(max_length=120)
    subject_tag = models.CharField(max_length=60, help_text="E.g. maths, dsa, os, dbms")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="created_rooms"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.name} [{self.subject_tag}]"


class RoomMembership(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="room_memberships")
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("room", "user")


class StudySession(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="sessions")
    started_at = models.DateTimeField(default=timezone.now)
    ended_at = models.DateTimeField(null=True, blank=True)

    def end(self) -> None:
        if not self.ended_at:
            self.ended_at = timezone.now()
            self.save(update_fields=["ended_at"])

    @property
    def is_active(self) -> bool:
        return self.ended_at is None


class ChatMessage(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="messages")
    session = models.ForeignKey(StudySession, on_delete=models.SET_NULL, null=True, blank=True, related_name="messages")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="chat_messages"
    )
    is_ai = models.BooleanField(default=False)
    is_doubt = models.BooleanField(default=False)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]


class NoteDocument(models.Model):
    room = models.OneToOneField(Room, on_delete=models.CASCADE, related_name="note_document")
    content = models.TextField(blank=True, default="")
    version = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)


class NoteOperation(models.Model):
    document = models.ForeignKey(NoteDocument, on_delete=models.CASCADE, related_name="operations")
    version = models.PositiveIntegerField()
    op_type = models.CharField(max_length=10, choices=[("insert", "insert"), ("delete", "delete")])
    pos = models.PositiveIntegerField()
    text = models.TextField(blank=True, default="")
    length = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["version", "id"]


class PomodoroState(models.Model):
    room = models.OneToOneField(Room, on_delete=models.CASCADE, related_name="pomodoro")
    is_running = models.BooleanField(default=False)
    phase = models.CharField(max_length=16, default="focus", choices=[("focus", "focus"), ("break", "break")])
    duration_seconds = models.PositiveIntegerField(default=25 * 60)
    remaining_seconds = models.PositiveIntegerField(default=25 * 60)
    started_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def snapshot(self) -> dict:
        remaining = self.remaining_seconds
        if self.is_running and self.started_at:
            elapsed = int((timezone.now() - self.started_at).total_seconds())
            remaining = max(0, self.remaining_seconds - elapsed)
        return {
            "is_running": self.is_running,
            "phase": self.phase,
            "duration_seconds": self.duration_seconds,
            "remaining_seconds": remaining,
        }

