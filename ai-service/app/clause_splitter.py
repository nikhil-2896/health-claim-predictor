import re

# "4.2 Room rent", "4.2.1 Cataract", "1. Definitions", "3) Exclusions".
# A bare number like "24 months" is NOT a heading: it needs a dot/paren
# and the next word must start with a capital letter or "(".
_NUMBERED_RE = re.compile(r"^(?P<label>\d{1,2}(?:\.\d{1,2}){1,3}|\d{1,2}[.)])\s+(?=[A-Z(])")

# Exclusion codes some insurers print: "Code- Excl07: Change of Gender", optionally behind an
# enumerator such as "iv." or "4.". Each coded exclusion is its own clause.
_CODE_RE = re.compile(
    r"^(?:(?:\d{1,2}|[ivxlcdm]+)[.)]\s+)?Code\s*-?\s*(?P<code>Excl\s?\d{2})\b", re.IGNORECASE
)

# Definitions with a quoted term: “Hospital” means ...
_TERM_RE = re.compile(r'^[“"](?P<term>[^”"]{2,80})[”"]')

# Definitions without quotes: "Room Rent means ...", "Break in Policy means ...".
# A short Title Case term (small words allowed inside), then "means".
_UNQUOTED_TERM_RE = re.compile(
    r"^(?P<term>[A-Z][\w/&()\-]*(?:\s+(?:of|and|in|for|to|the|or|a|an|[A-Z][\w/&()\-]*)){0,5})"
    r"\s+(?:means|shall mean|refers to|is defined as)\b"
)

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
# A bullet glyph starts a list item. Lettered or numbered lines ("a) Expenses ...") often start an
# intro paragraph instead, so only a real bullet marks where the list begins.
_BULLET_RE = re.compile(r"^\s*[•·*–-]\s")
_LIST_ITEM_RE = re.compile(r"^\s*(?:[•\-*·]|\(?[a-z0-9]{1,3}[.)])(?:\s|$)")

# label, section, page, text
_Group = tuple[str | None, str | None, int, str]


def is_definition(text: str) -> bool:
    """True when the clause starts with 'Term means ...' (quoted or not)."""
    first = next((line.strip() for line in text.splitlines() if line.strip()), "")
    return bool(_TERM_RE.match(first) or _UNQUOTED_TERM_RE.match(first))


def split_into_clauses(pages: list[str], max_chars: int = 1500, min_chars: int = 40) -> list[dict]:
    """
    Splits policy text into clauses at numbered headings, exclusion codes and definition terms.
    - a short parent heading ("4. Exclusions") is merged into its first child ("4.1 ..." or "Code- Excl04")
    - short sibling clauses ("6. Treatment outside India.") stay separate
    - clauses longer than max_chars are cut at line boundaries, and every continuation chunk
      repeats the clause's intro (everything before its first bullet), so a list never loses
      the sentence that says what the items mean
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
    if parent is None or child is None:
        return False
    if child.startswith(parent + "."):
        return True
    # "5. Permanent Exclusions" followed directly by "Code- Excl04: ..."
    return parent.isdigit() and child.lower().startswith("excl")


def _heading_label(line: str) -> str | None:
    match = _CODE_RE.match(line)
    if match:
        return match.group("code").replace(" ", "").capitalize()
    match = _NUMBERED_RE.match(line)
    if match:
        return match.group("label").rstrip(".)")
    match = _TERM_RE.match(line)
    if match:
        return match.group("term").strip().rstrip(":").strip()
    match = _UNQUOTED_TERM_RE.match(line)
    if match:
        return match.group("term").strip()
    return None


def _is_section(line: str) -> bool:
    return bool(_SECTION_RE.match(line) or _ANNEX_RE.match(line) or _ADMIN_RE.match(line))


def _group_by_heading(pages: list[str]) -> list[_Group]:
    groups: list[list] = []
    current: list | None = None
    base_section: str | None = None  # the last real heading
    section: str | None = None  # base_section, or base_section + " (list n)" after a numbering restart
    list_no = 1
    last_plain = 0  # last plain list number ("17." -> 17) seen in the current section

    for page_no, text in enumerate(pages, start=1):
        for raw in text.splitlines():
            line = " ".join(raw.split())
            if not line:
                continue
            if _is_section(line):
                base_section = section = line
                current = None
                list_no = 1
                last_plain = 0
                continue
            label = _heading_label(line)
            if label is not None:
                if label.isdigit():
                    number = int(label)
                    if number == 1 and last_plain >= 3:
                        # Numbering restarted after a real list: a new list began without a heading.
                        # It keeps the parent's name, so what is true of the parent (an exclusions
                        # section, an annexure to skip) stays true of the continuation.
                        list_no += 1
                        section = f"{base_section} (list {list_no})" if base_section else f"UNNAMED SECTION {list_no}"
                    last_plain = number
                current = [label, section, page_no, [line]]
                groups.append(current)
            else:
                if current is None:
                    current = [None, section, page_no, []]
                    groups.append(current)
                current[3].append(line)

    return [(label, sec, page, "\n".join(lines)) for label, sec, page, lines in groups]


def _pieces(text: str, limit: int) -> list[str]:
    """
    The clause's own lines, unchanged. Only a single line longer than `limit` is cut, at sentence
    boundaries (and, as a last resort, mid-line), so chunks stay verbatim slices of the original text.
    """
    pieces: list[str] = []
    for line in text.split("\n"):
        if len(line) <= limit:
            pieces.append(line)
            continue
        current = ""
        for sentence in _SENTENCE_SPLIT.split(line):
            while len(sentence) > limit:
                if current:
                    pieces.append(current)
                    current = ""
                pieces.append(sentence[:limit])
                sentence = sentence[limit:]
            if current and len(current) + 1 + len(sentence) > limit:
                pieces.append(current)
                current = sentence
            else:
                current = f"{current} {sentence}" if current else sentence
        if current:
            pieces.append(current)
    return pieces


def _pack_one(parts: list[str], start: int, budget: int) -> tuple[str, int]:
    """Greedily joins parts from `start` while they fit in `budget`. Returns (chunk, next index)."""
    current = parts[start]
    i = start + 1
    while i < len(parts) and len(current) + 1 + len(parts[i]) <= budget:
        current = f"{current}\n{parts[i]}"
        i += 1
    return current, i


def _context(text: str, limit: int) -> str:
    """
    What every continuation chunk repeats: the clause's heading plus its intro, that is, every line
    before the first bullet, cut at a line boundary to fit `limit`. Without any bullet it is the
    heading plus the line after it, unless that line already is a list item.
    """
    lines = text.split("\n")
    bullet = next((i for i, line in enumerate(lines) if i > 0 and _BULLET_RE.match(line)), None)
    if bullet is not None:
        end = bullet
    elif len(lines) > 1 and not _LIST_ITEM_RE.match(lines[1]):
        end = 2
    else:
        end = 1

    kept: list[str] = []
    size = 0
    for line in lines[:end]:
        extra = len(line) + (1 if kept else 0)
        if size + extra > limit:
            break
        kept.append(line)
        size += extra
    if kept:
        return "\n".join(kept)

    cut = lines[0][:limit]  # even the heading is longer than the limit
    position = cut.rfind(" ")
    return (cut[:position] if position >= limit // 3 else cut).rstrip()


def _chunk(text: str, max_chars: int) -> list[str]:
    """
    Splits a long clause into chunks of at most max_chars. Every chunk after the first starts with the
    clause's heading and intro, so the model still sees what the list items belong to.
    """
    if len(text) <= max_chars:
        return [text]

    parts = _pieces(text, max_chars // 3)
    first, i = _pack_one(parts, 0, max_chars)
    chunks = [first]
    context = _context(text, max_chars // 2)
    budget = max_chars - len(context) - 1
    while i < len(parts):
        body, i = _pack_one(parts, i, budget)
        chunks.append(f"{context}\n{body}")
    return chunks