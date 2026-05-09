from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.db.models import Q

from .forms import RoomCreateForm
from .models import ChatMessage, Room, RoomMembership, StudySession
from .services.pdf_notes import make_notes_from_pdf


def home(request):
    return render(request, "rooms/home.html")


@login_required
def browse(request):
    q = (request.GET.get("q") or "").strip()
    rooms = Room.objects.all().order_by("-created_at")
    if q:
        rooms = rooms.filter(Q(name__icontains=q) | Q(subject_tag__icontains=q))
    return render(request, "rooms/browse.html", {"rooms": rooms, "q": q})


@login_required
def create_room(request):
    if request.method == "POST":
        form = RoomCreateForm(request.POST)
        if form.is_valid():
            room = form.save(commit=False)
            room.created_by = request.user
            room.save()
            RoomMembership.objects.get_or_create(room=room, user=request.user)
            StudySession.objects.create(room=room)
            return redirect("rooms:room", room_id=room.id)
    else:
        form = RoomCreateForm()
    return render(request, "rooms/create_room.html", {"form": form})


@login_required
def room(request, room_id: int):
    room_obj = get_object_or_404(Room, id=room_id)
    RoomMembership.objects.get_or_create(room=room_obj, user=request.user)
    session = room_obj.sessions.filter(ended_at__isnull=True).order_by("-started_at").first()
    if not session:
        session = StudySession.objects.create(room=room_obj)
    recent = room_obj.messages.select_related("user").order_by("-created_at")[:50]
    recent = reversed(list(recent))
    return render(
        request,
        "rooms/room.html",
        {"room": room_obj, "session": session, "recent_messages": recent},
    )


@login_required
def generate_pdf_notes(request, room_id: int):
    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "POST required."}, status=405)

    room_obj = get_object_or_404(Room, id=room_id)
    RoomMembership.objects.get_or_create(room=room_obj, user=request.user)
    upload = request.FILES.get("pdf")
    if not upload:
        return JsonResponse({"ok": False, "error": "Please choose a PDF file."}, status=400)
    if not upload.name.lower().endswith(".pdf"):
        return JsonResponse({"ok": False, "error": "Only PDF files are supported."}, status=400)

    result = make_notes_from_pdf(file_obj=upload, subject_tag=room_obj.subject_tag, filename=upload.name, user=request.user)
    if not result.ok:
        return JsonResponse({"ok": False, "error": result.message}, status=400)
    return JsonResponse({"ok": True, "notes": result.notes, "message": result.message})


@login_required
def end_session(request, room_id: int):
    room_obj = get_object_or_404(Room, id=room_id)
    session = room_obj.sessions.filter(ended_at__isnull=True).order_by("-started_at").first()
    if not session:
        return redirect("rooms:summary", room_id=room_obj.id)
    session.end()
    return redirect("rooms:summary", room_id=room_obj.id)


@login_required
def session_summary(request, room_id: int):
    room_obj = get_object_or_404(Room, id=room_id)
    session = room_obj.sessions.order_by("-started_at").first()
    if not session:
        raise Http404("No session yet.")
    messages = ChatMessage.objects.filter(session=session).select_related("user").order_by("created_at", "id")
    doubts = [m for m in messages if m.is_doubt]
    ai_answers = [m for m in messages if m.is_ai]
    return render(
        request,
        "rooms/session_summary.html",
        {"room": room_obj, "session": session, "messages": messages, "doubts": doubts, "ai_answers": ai_answers},
    )


@login_required
def download_summary(request, room_id: int):
    room_obj = get_object_or_404(Room, id=room_id)
    session = room_obj.sessions.order_by("-started_at").first()
    if not session:
        raise Http404("No session yet.")
    messages = ChatMessage.objects.filter(session=session).select_related("user").order_by("created_at", "id")

    lines: list[str] = []
    lines.append(f"StudySync — Session Summary")
    lines.append(f"Room: {room_obj.name} [{room_obj.subject_tag}]")
    lines.append(f"Started: {session.started_at.isoformat()}")
    lines.append(f"Ended: {session.ended_at.isoformat() if session.ended_at else 'ACTIVE'}")
    lines.append("")
    lines.append("Transcript (doubts + AI answers included):")
    lines.append("")
    for m in messages:
        who = "AI" if m.is_ai else (m.user.username if m.user else "Unknown")
        lines.append(f"[{m.created_at.strftime('%Y-%m-%d %H:%M:%S')}] {who}: {m.text}")

    content = "\n".join(lines) + "\n"
    filename = f"studysync_room_{room_obj.id}_session_{session.id}.txt"
    resp = HttpResponse(content, content_type="text/plain; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp
