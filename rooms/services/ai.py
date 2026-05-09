from __future__ import annotations

import time
from dataclasses import dataclass

import requests
from django.conf import settings
from accounts.models import Profile


@dataclass(frozen=True)
class AIAnswer:
    text: str
    ok: bool


def answer_doubt(*, subject_tag: str, question: str) -> AIAnswer:
    return answer_doubt_for_user(user=None, subject_tag=subject_tag, question=question)


def answer_doubt_for_user(*, user, subject_tag: str, question: str) -> AIAnswer:
    gemini_key = _gemini_key_for_user(user)
    if gemini_key:
        prompt = (
            "You are a helpful study-room tutor. Explain clearly and step-by-step, "
            "tailored to the room subject. If the question is ambiguous, ask one short clarifying question.\n\n"
            f"Room subject: {subject_tag}\nStudent doubt: {question.strip()}"
        )
        return _ask_gemini(api_key=gemini_key, prompt=prompt, temperature=0.3)

    api_key = getattr(settings, "OPENAI_API_KEY", None)
    model = getattr(settings, "OPENAI_MODEL", "gpt-4.1-mini")
    if not api_key:
        return AIAnswer(
            ok=False,
            text="AI is not configured on this server (missing OPENAI_API_KEY).",
        )

    system_prompt = (
        "You are a helpful study-room tutor. "
        "Explain clearly and step-by-step, tailored to the room subject. "
        "If the question is ambiguous, ask one short clarifying question."
    )
    user_prompt = f"Room subject: {subject_tag}\nStudent doubt: {question.strip()}\n"

    try:
        resp = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.3,
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        content = (data.get("choices") or [{}])[0].get("message", {}).get("content") or ""
        content = content.strip() or "I couldn't generate an answer right now."
        return AIAnswer(ok=True, text=content)
    except Exception as exc:
        return AIAnswer(ok=False, text=_safe_ai_error("OpenAI request failed", exc))


def generate_notes_from_text(*, subject_tag: str, source_title: str, source_text: str) -> AIAnswer:
    return generate_notes_from_text_for_user(
        user=None,
        subject_tag=subject_tag,
        source_title=source_title,
        source_text=source_text,
    )


def generate_notes_from_text_for_user(*, user, subject_tag: str, source_title: str, source_text: str) -> AIAnswer:
    gemini_key = _gemini_key_for_user(user)
    if gemini_key:
        prompt = (
            "You are a focused study assistant. Turn uploaded study material into clean, useful notes. "
            "Use headings, bullet points, definitions, formulas when present, and a short revision checklist. "
            "Do not invent facts that are not supported by the material.\n\n"
            f"Room subject: {subject_tag}\n"
            f"PDF filename: {source_title}\n\n"
            "Create concise but complete study notes from this extracted PDF text:\n\n"
            f"{source_text.strip()}"
        )
        return _ask_gemini(api_key=gemini_key, prompt=prompt, temperature=0.2)

    api_key = getattr(settings, "OPENAI_API_KEY", None)
    model = getattr(settings, "OPENAI_MODEL", "gpt-4.1-mini")
    if not api_key:
        return AIAnswer(
            ok=True,
            text=_fallback_notes(subject_tag=subject_tag, source_title=source_title, source_text=source_text),
        )

    system_prompt = (
        "You are a focused study assistant. Turn uploaded study material into clean, useful notes. "
        "Use headings, bullet points, definitions, formulas when present, and a short revision checklist. "
        "Do not invent facts that are not supported by the material."
    )
    user_prompt = (
        f"Room subject: {subject_tag}\n"
        f"PDF filename: {source_title}\n\n"
        "Create concise but complete study notes from this extracted PDF text:\n\n"
        f"{source_text.strip()}"
    )

    try:
        resp = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": 0.2,
            },
            timeout=45,
        )
        resp.raise_for_status()
        data = resp.json()
        content = (data.get("choices") or [{}])[0].get("message", {}).get("content") or ""
        content = content.strip() or "I couldn't generate notes from this PDF right now."
        return AIAnswer(ok=True, text=content)
    except Exception as exc:
        return AIAnswer(ok=False, text=_safe_ai_error("OpenAI notes request failed", exc))


def _fallback_notes(*, subject_tag: str, source_title: str, source_text: str) -> str:
    paragraphs = [p.strip() for p in source_text.splitlines() if len(p.strip()) > 60]
    highlights = paragraphs[:12]
    lines = [
        f"# Notes from {source_title}",
        "",
        f"Subject: {subject_tag}",
        "",
        "AI is not configured, so these are extractive notes from the readable PDF text.",
        "",
        "## Key Points",
    ]
    if highlights:
        lines.extend(f"- {p[:420]}" for p in highlights)
    else:
        lines.append("- The PDF text was extracted, but it did not contain enough structured paragraphs.")
    lines.extend(
        [
            "",
            "## Revision Checklist",
            "- Review the key points above.",
            "- Mark definitions, examples, formulas, or diagrams from the original PDF.",
            "- Ask room doubts with ? if any concept is unclear.",
        ]
    )
    return "\n".join(lines)


def _gemini_key_for_user(user) -> str:
    if not user or not getattr(user, "is_authenticated", False):
        return ""
    try:
        profile, _ = Profile.objects.get_or_create(user=user)
        return (profile.gemini_api_key or "").strip()
    except Exception:
        return ""


def _ask_gemini(*, api_key: str, prompt: str, temperature: float) -> AIAnswer:
    configured_model = getattr(settings, "GEMINI_MODEL", "gemini-2.5-flash")
    models = _gemini_model_candidates(configured_model)
    last_error: Exception | None = None

    for model in models:
        result, error, should_try_next = _try_gemini_model(
            api_key=api_key,
            model=model,
            prompt=prompt,
            temperature=temperature,
        )
        if result is not None:
            return result
        if error is not None:
            last_error = error
        if not should_try_next:
            break

    if last_error is not None:
        return AIAnswer(ok=False, text=_safe_ai_error("Gemini request failed", last_error))
    return AIAnswer(
        ok=False,
        text="Gemini request failed: no compatible Gemini model was available for this API key.",
    )


def _gemini_model_candidates(configured_model: str) -> list[str]:
    candidates = [
        configured_model,
        "gemini-2.5-flash",
        "gemini-2.0-flash",
        "gemini-2.0-flash-001",
        "gemini-1.5-flash",
    ]
    unique: list[str] = []
    for model in candidates:
        model = (model or "").strip()
        if model and model not in unique:
            unique.append(model)
    return unique


def _try_gemini_model(
    *, api_key: str, model: str, prompt: str, temperature: float
) -> tuple[AIAnswer | None, Exception | None, bool]:
    try:
        resp = None
        for attempt in range(3):
            resp = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                params={"key": api_key},
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": temperature},
                },
                timeout=45,
            )
            if resp.status_code not in {502, 503, 504}:
                break
            if attempt < 2:
                time.sleep(0.8 * (attempt + 1))

        if resp is None:
            return None, RuntimeError("Gemini request did not run."), False
        if resp.status_code == 404:
            return None, requests.HTTPError(response=resp), True
        if resp.status_code in {502, 503, 504}:
            return None, requests.HTTPError(response=resp), True
        if resp.status_code == 429:
            return AIAnswer(
                ok=False,
                text=(
                    "Gemini is rate-limited or out of quota for this API key right now. "
                    "Wait a bit, check your Google AI Studio quota/billing, or save a different Gemini API key in Settings."
                ),
            ), None, False
        resp.raise_for_status()
        data = resp.json()
        parts = (((data.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
        content = "\n".join((part.get("text") or "").strip() for part in parts if part.get("text")).strip()
        return AIAnswer(ok=True, text=content or "Gemini did not return a response."), None, False
    except Exception as exc:
        return None, exc, False


def _safe_ai_error(prefix: str, exc: Exception) -> str:
    if isinstance(exc, requests.HTTPError) and exc.response is not None:
        status = exc.response.status_code
        if status == 401 or status == 403:
            return f"{prefix}: API key was rejected. Check the key saved in Settings."
        if status == 429:
            return (
                f"{prefix}: rate limit or quota exceeded. "
                "Wait a bit, check provider quota/billing, or save a different API key in Settings."
            )
        if status == 404:
            return (
                f"{prefix}: no compatible Gemini model was found for this API key/API version. "
                "Try creating a fresh key in Google AI Studio or set GEMINI_MODEL to a model listed for your key."
            )
        if status in {502, 503, 504}:
            return (
                f"{prefix}: Gemini is temporarily busy. "
                "Wait a minute and try again; the app will automatically retry and try fallback models."
            )
        return f"{prefix}: provider returned HTTP {status}."
    return f"{prefix}. Please try again."
