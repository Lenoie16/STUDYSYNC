from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO

from .ai import AIAnswer, generate_notes_from_text_for_user


MAX_PDF_BYTES = 12 * 1024 * 1024
MAX_EXTRACTED_CHARS = 28000


@dataclass(frozen=True)
class PDFNotesResult:
    ok: bool
    message: str
    notes: str = ""


def _extract_pdf_text(file_obj) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("PDF reading needs the pypdf package. Run: pip install -r requirements.txt") from exc

    data = file_obj.read()
    if len(data) > MAX_PDF_BYTES:
        raise ValueError("PDF is too large. Please upload a file under 12 MB.")

    reader = PdfReader(BytesIO(data))
    pages: list[str] = []
    for index, page in enumerate(reader.pages[:45], start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append(f"Page {index}\n{text}")
        if sum(len(p) for p in pages) >= MAX_EXTRACTED_CHARS:
            break

    extracted = "\n\n".join(pages).strip()
    if not extracted:
        raise ValueError("I could not read text from this PDF. It may be scanned images instead of selectable text.")
    return extracted[:MAX_EXTRACTED_CHARS]


def make_notes_from_pdf(*, file_obj, subject_tag: str, filename: str, user=None) -> PDFNotesResult:
    try:
        extracted = _extract_pdf_text(file_obj)
    except Exception as exc:
        return PDFNotesResult(ok=False, message=str(exc))

    answer: AIAnswer = generate_notes_from_text_for_user(
        user=user,
        subject_tag=subject_tag,
        source_title=filename,
        source_text=extracted,
    )
    return PDFNotesResult(ok=answer.ok, message="Notes generated." if answer.ok else answer.text, notes=answer.text)
