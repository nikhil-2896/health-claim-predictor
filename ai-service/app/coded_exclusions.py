import re

from app.rule_models import VerifiedRule

# "iv. Code- Excl07: Change of Gender treatments", "Code-EXCL05: ...", "4. Code- Excl03: ..."
_CODE_LINE_RE = re.compile(
    r"^(?:(?:\d{1,2}|[ivxlcdm]+)[.)]\s+)?Code\s*-?\s*(?P<code>Excl\s?\d{2})\b(?P<rest>.*)$",
    re.IGNORECASE,
)
_NAME_PREFIX_RE = re.compile(r"^exclusion\s+name\s*:\s*", re.IGNORECASE)

# Codes 01 to 03 are waiting periods, not exclusions: the model reads those.
_WAITING_CODES = {"excl01", "excl02", "excl03"}
_MAX_NAME = 120

REVIEW_REASON = (
    "read from the exclusion code heading by a fixed pattern (no AI); "
    "check the clause for conditions under which it does not apply"
)


def _clean_name(rest: str) -> str:
    text = _NAME_PREFIX_RE.sub("", rest.lstrip(" :-–"))
    head, separator, _ = text.partition(":")
    name = head if separator and head.strip() else text
    name = name.strip(" .;:,-–")
    if len(name) > _MAX_NAME:
        cut = name[:_MAX_NAME]
        name = cut[: cut.rfind(" ")] if " " in cut else cut
    return name.strip(" .;:,-–")


def _find_heading(text: str) -> tuple[str, str, str] | None:
    """(code, heading line, name) of the first exclusion-code line in the clause, if any."""
    for raw in text.split("\n"):
        line = raw.strip()
        match = _CODE_LINE_RE.match(line)
        if match:
            code = match.group("code").replace(" ", "").lower()
            return code, line, _clean_name(match.group("rest"))
    return None


def coded_exclusions(clauses: list[dict], existing: list[VerifiedRule]) -> list[VerifiedRule]:
    """
    Standard exclusions are printed as 'Code- Excl07: Change of Gender treatments'. The model tends to
    return nothing for such short clauses, so they are read here with a fixed pattern. A code the model
    already produced rules for is left alone, and so is a waiting-period code. Every rule produced here
    is flagged for review: conditions that make an exclusion not apply can sit in the next clause.
    """
    seen: set[str] = set()
    covered = {r.clause_index for r in existing if r.rule_type == "EXCLUSION"}
    for clause in clauses:
        if clause["index"] in covered:
            heading = _find_heading(clause["text"])
            if heading:
                seen.add(heading[0])

    found: list[VerifiedRule] = []
    for clause in clauses:
        if clause["index"] in covered:
            continue
        heading = _find_heading(clause["text"])
        if heading is None:
            continue
        code, line, name = heading
        if code in _WAITING_CODES or code in seen or len(name) < 3 or len(line) < 10:
            continue
        seen.add(code)
        found.append(
            VerifiedRule(
                rule_type="EXCLUSION",
                key=name.lower(),
                value=None,
                unit="NONE",
                condition="ALWAYS",
                condition_text=None,
                clause_index=clause["index"],
                evidence=[line],
                confidence="MEDIUM",
                needs_review=True,
                review_reason=REVIEW_REASON,
            )
        )
    return found