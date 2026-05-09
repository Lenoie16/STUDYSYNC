from __future__ import annotations

import json
from typing import Any

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import AnonymousUser
from django.db import transaction
from django.utils import timezone

from .models import ChatMessage, NoteDocument, NoteOperation, PomodoroState, Room, RoomMembership, StudySession
from .services.ai import answer_doubt_for_user
from .services.notes import TextOp, apply_op, transform_against_history


def _is_authenticated(scope) -> bool:
    user = scope.get("user")
    if not user or isinstance(user, AnonymousUser):
        return False
    return bool(getattr(user, "is_authenticated", False))


@database_sync_to_async
def _get_room(room_id: int) -> Room:
    return Room.objects.get(id=room_id)


@database_sync_to_async
def _ensure_membership(room: Room, user) -> None:
    RoomMembership.objects.get_or_create(room=room, user=user)


@database_sync_to_async
def _get_or_create_active_session(room: Room) -> StudySession:
    session = room.sessions.filter(ended_at__isnull=True).order_by("-started_at").first()
    if session:
        return session
    return StudySession.objects.create(room=room)


@database_sync_to_async
def _save_chat_message(
    *, room: Room, session: StudySession | None, user, text: str, is_ai: bool, is_doubt: bool
) -> ChatMessage:
    return ChatMessage.objects.create(
        room=room,
        session=session,
        user=None if is_ai else user,
        text=text,
        is_ai=is_ai,
        is_doubt=is_doubt,
    )


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        if not _is_authenticated(self.scope):
            await self.close(code=4401)
            return

        self.room_id = int(self.scope["url_route"]["kwargs"]["room_id"])
        self.room_group_name = f"room_chat_{self.room_id}"

        self.room = await _get_room(self.room_id)
        await _ensure_membership(self.room, self.scope["user"])
        self.session = await _get_or_create_active_session(self.room)

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        payload = json.loads(text_data or "{}")
        text = (payload.get("text") or "").strip()
        if not text:
            return

        is_doubt = text.startswith("?")
        user = self.scope["user"]

        msg = await _save_chat_message(
            room=self.room, session=self.session, user=user, text=text, is_ai=False, is_doubt=is_doubt
        )

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat.message",
                "id": msg.id,
                "user": user.username,
                "is_ai": False,
                "is_doubt": is_doubt,
                "text": text,
                "created_at": msg.created_at.isoformat(),
            },
        )

        if is_doubt:
            question = text.lstrip("?").strip()
            ai = await database_sync_to_async(answer_doubt_for_user)(
                user=user,
                subject_tag=self.room.subject_tag,
                question=question,
            )
            ai_msg = await _save_chat_message(
                room=self.room, session=self.session, user=user, text=ai.text, is_ai=True, is_doubt=False
            )
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "chat.message",
                    "id": ai_msg.id,
                    "user": "AI",
                    "is_ai": True,
                    "is_doubt": False,
                    "text": ai.text,
                    "created_at": ai_msg.created_at.isoformat(),
                    "ai_ok": ai.ok,
                },
            )

    async def chat_message(self, event: dict[str, Any]):
        await self.send(text_data=json.dumps(event))


@database_sync_to_async
def _get_document(room: Room) -> NoteDocument:
    return room.note_document


@database_sync_to_async
def _apply_note_op(
    *, document_id: int, base_version: int, incoming: TextOp
) -> tuple[NoteDocument, NoteOperation, TextOp]:
    with transaction.atomic():
        document = NoteDocument.objects.select_for_update().get(id=document_id)
        if base_version > document.version:
            base_version = document.version

        history_qs = NoteOperation.objects.filter(document=document, version__gt=base_version).order_by("version", "id")
        history = [TextOp(op_type=o.op_type, pos=o.pos, text=o.text, length=o.length) for o in history_qs]

        transformed = transform_against_history(incoming, history)

        document.content = apply_op(document.content, transformed)
        document.version += 1
        document.save(update_fields=["content", "version", "updated_at"])

        op_row = NoteOperation.objects.create(
            document=document,
            version=document.version,
            op_type=transformed.op_type,
            pos=transformed.pos,
            text=transformed.text,
            length=transformed.length,
        )
        return document, op_row, transformed


class NotesConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        if not _is_authenticated(self.scope):
            await self.close(code=4401)
            return

        self.room_id = int(self.scope["url_route"]["kwargs"]["room_id"])
        self.group_name = f"room_notes_{self.room_id}"

        self.room = await _get_room(self.room_id)
        await _ensure_membership(self.room, self.scope["user"])

        doc = await _get_document(self.room)
        self.document_id = doc.id

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        await self.send(
            text_data=json.dumps(
                {
                    "type": "notes.init",
                    "content": doc.content,
                    "version": doc.version,
                    "updated_at": doc.updated_at.isoformat(),
                }
            )
        )

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        payload = json.loads(text_data or "{}")
        if payload.get("type") != "notes.op":
            return

        base_version = int(payload.get("base_version") or 0)
        op_type = payload.get("op_type")
        pos = int(payload.get("pos") or 0)
        text = payload.get("text") or ""
        length = int(payload.get("length") or 0)

        if op_type not in {"insert", "delete"}:
            return

        incoming = TextOp(op_type=op_type, pos=pos, text=text, length=length)
        document, op_row, transformed = await _apply_note_op(
            document_id=self.document_id, base_version=base_version, incoming=incoming
        )

        await self.channel_layer.group_send(
            self.group_name,
            {
                "type": "notes.applied",
                "version": document.version,
                "op": {"op_type": transformed.op_type, "pos": transformed.pos, "text": transformed.text, "length": transformed.length},
                "updated_at": document.updated_at.isoformat(),
            },
        )

    async def notes_applied(self, event: dict[str, Any]):
        await self.send(text_data=json.dumps(event))


@database_sync_to_async
def _get_pomo(room: Room) -> PomodoroState:
    return room.pomodoro


@database_sync_to_async
def _update_pomo(room: Room, action: str, value: Any | None) -> PomodoroState:
    with transaction.atomic():
        pomo = PomodoroState.objects.select_for_update().get(room=room)
        now = timezone.now()

        if action == "start":
            if not pomo.is_running:
                pomo.is_running = True
                pomo.started_at = now
                pomo.save(update_fields=["is_running", "started_at", "updated_at"])
            return pomo

        if action == "pause":
            if pomo.is_running and pomo.started_at:
                elapsed = int((now - pomo.started_at).total_seconds())
                pomo.remaining_seconds = max(0, pomo.remaining_seconds - elapsed)
                pomo.is_running = False
                pomo.started_at = None
                pomo.save(update_fields=["remaining_seconds", "is_running", "started_at", "updated_at"])
            return pomo

        if action == "reset":
            pomo.is_running = False
            pomo.started_at = None
            pomo.remaining_seconds = pomo.duration_seconds
            pomo.save(update_fields=["is_running", "started_at", "remaining_seconds", "updated_at"])
            return pomo

        if action == "set_duration":
            seconds = int(value or 0)
            seconds = max(60, min(60 * 60 * 4, seconds))
            pomo.duration_seconds = seconds
            if not pomo.is_running:
                pomo.remaining_seconds = seconds
            pomo.save(update_fields=["duration_seconds", "remaining_seconds", "updated_at"])
            return pomo

        if action == "switch_phase":
            phase = value if value in {"focus", "break"} else "focus"
            pomo.phase = phase
            pomo.is_running = False
            pomo.started_at = None
            pomo.duration_seconds = 25 * 60 if phase == "focus" else 5 * 60
            pomo.remaining_seconds = pomo.duration_seconds
            pomo.save(
                update_fields=[
                    "phase",
                    "is_running",
                    "started_at",
                    "duration_seconds",
                    "remaining_seconds",
                    "updated_at",
                ]
            )
            return pomo

        return pomo


class PomodoroConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        if not _is_authenticated(self.scope):
            await self.close(code=4401)
            return

        self.room_id = int(self.scope["url_route"]["kwargs"]["room_id"])
        self.group_name = f"room_pomo_{self.room_id}"

        self.room = await _get_room(self.room_id)
        await _ensure_membership(self.room, self.scope["user"])

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        pomo = await _get_pomo(self.room)
        await self.send(text_data=json.dumps({"type": "pomo.state", "state": pomo.snapshot()}))

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        payload = json.loads(text_data or "{}")
        if payload.get("type") != "pomo.action":
            return
        action = payload.get("action")
        value = payload.get("value")
        if action not in {"start", "pause", "reset", "set_duration", "switch_phase"}:
            return
        pomo = await _update_pomo(self.room, action, value)
        await self.channel_layer.group_send(
            self.group_name, {"type": "pomo.broadcast", "state": pomo.snapshot(), "server_time": timezone.now().isoformat()}
        )

    async def pomo_broadcast(self, event: dict[str, Any]):
        payload = dict(event)
        payload.pop("type", None)
        await self.send(text_data=json.dumps({"type": "pomo.state", **payload}))
