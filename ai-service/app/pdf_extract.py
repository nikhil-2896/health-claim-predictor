import re
from collections import Counter

import pymupdf

MAX_PAGES = 300
MAX_TEXT_CHARS = 2_000_000
MIN_CHARS_PER_PAGE = 40

_BULLET = "•"
_PRIVATE_USE_RE = re.compile("[\ue000-\uf8ff]")  # symbol-font bullets such as \uf0b7
_NOISE_LINES = {"I", "|"}  # stray decoration characters
_PAGE_NUMBER_RE = re.compile(
    r"^(?:(?:page\s+)?\d+\s*(?:of|/)\s*\d+|page\s+\d+)$", re.IGNORECASE
)


class PdfError(Exception):
    """Raised for PDFs we cannot process (corrupt, encrypted, too long)."""


def extract_pages(data: bytes) -> list[str]:
    """Returns the raw text of each page."""
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise PdfError("Could not open PDF") from exc
    with doc:
        if doc.needs_pass:
            raise PdfError("PDF is password protected")
        if doc.page_count > MAX_PAGES:
            raise PdfError(f"PDF has too many pages (max {MAX_PAGES})")
        pages: list[str] = []
        total_chars = 0
        for page in doc:
            text = page.get_text("text")
            total_chars += len(text)
            if total_chars > MAX_TEXT_CHARS:
                raise PdfError("PDF text exceeds maximum allowed size")
            pages.append(text)
        return pages


def _norm(line: str) -> str:
    return " ".join(_PRIVATE_USE_RE.sub(_BULLET, line).split())


def clean_pages(pages: list[str]) -> list[str]:
    """
    Removes repeated headers/footers, 'Page X of Y' lines and stray marks,
    turns symbol-font bullets into '•' and joins a lone bullet to the line after it.
    """
    counts: Counter[str] = Counter()
    for text in pages:
        counts.update({_norm(line) for line in text.splitlines() if line.strip()})

    threshold = max(3, int(len(pages) * 0.4))
    repeated = {line for line, n in counts.items() if n >= threshold and len(line) < 120}

    cleaned: list[str] = []
    for text in pages:
        kept: list[str] = []
        pending_bullet = False
        for line in text.splitlines():
            norm = _norm(line)
            if not norm:
                continue
            if norm == _BULLET:
                pending_bullet = True
                continue
            if norm in repeated or norm in _NOISE_LINES or _PAGE_NUMBER_RE.match(norm):
                continue
            if pending_bullet and not norm.startswith(_BULLET):
                norm = f"{_BULLET} {norm}"
            pending_bullet = False
            kept.append(norm)
        cleaned.append("\n".join(kept))
    return cleaned


def find_scanned_pages(pages: list[str]) -> list[int]:
    """1-based numbers of pages with almost no text (likely scanned images, need OCR)."""
    return [i for i, text in enumerate(pages, start=1) if len(text.strip()) < MIN_CHARS_PER_PAGE]