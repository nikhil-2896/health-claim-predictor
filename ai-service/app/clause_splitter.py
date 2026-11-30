import re

# "4.2 Room rent", "4.2.1 Cataract", "1. Definitions", "3) Exclusions".
# A bare number like "24 months" is NOT a heading: it needs a dot/paren
# and the next word must start with a capital letter or "(".
_NUMBERED_RE = re.compile(r"^(?P<label>\d{1,2}(?:\.\d{1,2}){1,3}|\d{1,2}[.)])\s+(?=[A-Z(])")

# Definitions: a line starting with a quoted term, e.g. “Hospital” means ...
_TERM_RE = re.compile(r'^[“"](?P<term>[^”"]{2,80})[”"]')

# Section headings in ALL CAPS: "EXCLUSIONS", "SECTION 2 - BENEFITS"
_SECTION_RE = re.compile(
    r"^(?:[A-Z][A-Z &/,\-–]{5,78}[A-Z]"
    r"|(?:SECTION|PART|CHAPTER|ANNEXURE|SCHEDULE)\s+[A-Z0-9]+\b[A-Z0-9 &/,\-–:]{0,60})$"
)

# "Annexure A - Day Care List" (Title Case). A line ending in "." is a sentence, not a heading.
_ANNEX_RE = re.compile(r"^(?:annexure|appendix)\b[^.]{0,70}$", re.IGNORECASE)

# Standard administrative headings that insurers print in Title Case.
_ADMIN_RE = re.compile(
    r"^(?:[IVX]+\.\s+)?(?:"
    r"claims?\s+(?:procedures?|submission|processing)"
    r"|communications?"
    r"|grievance[a-z ,&/]{0,40}"
    r"|(?:insurance\s+)?ombudsman"
    r"|subrogation"
    r"|multiple\s+policies"
    r"|cumulative\s+bonus"
    r"|cancellation"
    r"|disclosure[a-z ,&/]{0,30}"
    r")(?:\s*\([^)]{1,20}\))?\s*:?\s*$",
    re.IGNORECASE,
)

_SENTENCE_SPLIT = re.compile(r"(?<=[.;:])\s+")

# label, section, page, text
_Group = tuple[str | None, str | None, int, str]


def split_into_clauses(pages: list[str], max_chars: int = 1500, min_chars: int = 40) -> list[dict]:
    """
    Splits policy text into clauses at numbered headings and quoted definition terms.
    - a short parent heading ("4. Exclusions") is merged into its first child ("4.1 ...")
    - short sibling clauses ("6. Treatment outside India.") stay separate
    - clauses longer than max_chars are cut at sentence boundaries
    Returns dicts: {index, label, section, page, text}
    """
    groups = _group_by_heading(pages)

    merged: list[_Group] = []
    carry: tuple[str, int] | None = None
    for i, (label, section, page, text) in enumerate(groups):
        if carry:
            text = f"{carry[0]}\n{text}"
            page = carry[1]
            carry = None
        next_label = groups[i + 1][0] if i + 1 < len(groups) else None
        if len(text) < min_chars and _is_child(label, next_label):
            carry = (text, page)
            continue
        merged.append((label, section, page, text))

    clauses: list[dict] = []
    for label, section, page, text in merged:
        for chunk in _chunk(text, max_chars):
            clauses.append(
                {"index": len(clauses) + 1, "label": label, "section": section, "page": page, "text": chunk}
            )
    return clauses


def _is_child(parent: str | None, child: str | None) -> bool:
    return parent is not None and child is not None and child.startswith(parent + ".")


def _heading_label(line: str) -> str | None:
    match = _NUMBERED_RE.match(line)
    if match:
        return match.group("label").rstrip(".)")
    match = _TERM_RE.match(line)
    if match:
        return match.group("term").strip().rstrip(":").strip()
    return None


def _is_section(line: str) -> bool:
    return bool(_SECTION_RE.match(line) or _ANNEX_RE.match(line) or _ADMIN_RE.match(line))


def _group_by_heading(pages: list[str]) -> list[_Group]:
    groups: list[list] = []
    current: list | None = None
    section: str | None = None
    last_plain = 0  # last plain list number ("17." -> 17) seen in the current section
    unnamed = 0

    for page_no, text in enumerate(pages, start=1):
        for raw in text.splitlines():
            line = " ".join(raw.split())
            if not line:
                continue
            if _is_section(line):
                section = line
                current = None
                last_plain = 0
                continue
            label = _heading_label(line)
            if label is not None:
                if label.isdigit():
                    number = int(label)
                    if number == 1 and last_plain >= 3:
                        # numbering restarted after a real list: a new section began without a heading
                        unnamed += 1
                        section = f"UNNAMED SECTION {unnamed}"
                    last_plain = number
                current = [label, section, page_no, [line]]
                groups.append(current)
            else:
                if current is None:
                    current = [None, section, page_no, []]
                    groups.append(current)
                current[3].append(line)

    return [(label, sec, page, "\n".join(lines)) for label, sec, page, lines in groups]


def _chunk(text: str, max_chars: int) -> list[str]:
    if len(text) <= max_chars:
        return [text]

    parts: list[str] = []
    for part in _SENTENCE_SPLIT.split(text):
        while len(part) > max_chars:
            parts.append(part[:max_chars])
            part = part[max_chars:]
        parts.append(part)

    chunks: list[str] = []
    current = ""
    for part in parts:
        if current and len(current) + 1 + len(part) > max_chars:
            chunks.append(current)
            current = part
        else:
            current = f"{current} {part}" if current else part
    if current:
        chunks.append(current)
    return chunks