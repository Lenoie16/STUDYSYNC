from __future__ import annotations

from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.shortcuts import redirect
from django.shortcuts import render

from .models import Profile


@login_required
def profile(request):
    return render(request, "accounts/profile.html")


@login_required
def settings(request):
    profile_obj, _ = Profile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        profile_obj.display_name = (request.POST.get("display_name") or "").strip()
        new_key = (request.POST.get("gemini_api_key") or "").strip()
        if request.POST.get("clear_gemini_api_key"):
            profile_obj.gemini_api_key = ""
        elif new_key:
            profile_obj.gemini_api_key = new_key
        profile_obj.save(update_fields=["display_name", "gemini_api_key"])
        messages.success(request, "Settings saved.")
        return redirect("accounts:settings")

    masked_key = ""
    if profile_obj.gemini_api_key:
        masked_key = f"{profile_obj.gemini_api_key[:6]}...{profile_obj.gemini_api_key[-4:]}"
    return render(request, "accounts/settings.html", {"masked_key": masked_key})


def signup(request):
    if request.user.is_authenticated:
        return redirect("rooms:browse")

    error = None
    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""
        password2 = request.POST.get("password2") or ""

        if not username:
            error = "Username is required."
        elif password != password2:
            error = "Passwords do not match."
        else:
            try:
                validate_password(password)
                User = get_user_model()
                user = User.objects.create_user(username=username, password=password)
                login(request, user)
                return redirect("rooms:browse")
            except ValidationError as exc:
                error = " ".join(exc.messages) if getattr(exc, "messages", None) else str(exc)
            except IntegrityError:
                error = "That username is already taken."

    return render(request, "accounts/signup.html", {"error": error})
