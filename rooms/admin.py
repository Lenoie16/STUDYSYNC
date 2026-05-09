from django.contrib import admin

from .models import ChatMessage, NoteDocument, NoteOperation, PomodoroState, Room, RoomMembership, StudySession


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "subject_tag", "created_by", "created_at")
    search_fields = ("name", "subject_tag")


@admin.register(RoomMembership)
class RoomMembershipAdmin(admin.ModelAdmin):
    list_display = ("id", "room", "user", "joined_at")


@admin.register(StudySession)
class StudySessionAdmin(admin.ModelAdmin):
    list_display = ("id", "room", "started_at", "ended_at")


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ("id", "room", "session", "user", "is_ai", "is_doubt", "created_at")
    search_fields = ("text",)


@admin.register(NoteDocument)
class NoteDocumentAdmin(admin.ModelAdmin):
    list_display = ("id", "room", "version", "updated_at")


@admin.register(NoteOperation)
class NoteOperationAdmin(admin.ModelAdmin):
    list_display = ("id", "document", "version", "op_type", "pos", "length", "created_at")


@admin.register(PomodoroState)
class PomodoroStateAdmin(admin.ModelAdmin):
    list_display = ("id", "room", "is_running", "phase", "remaining_seconds", "updated_at")

