from __future__ import annotations

from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import NoteDocument, PomodoroState, Room


@receiver(post_save, sender=Room)
def create_room_related(sender, instance: Room, created: bool, **kwargs):
    if not created:
        return
    NoteDocument.objects.create(room=instance)
    PomodoroState.objects.create(room=instance)

