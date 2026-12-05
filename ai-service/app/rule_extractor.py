import re
from dataclasses import dataclass
from typing import Protocol

from pydantic import ValidationError

from app.clause_splitter import is_definition
from app.coded_exclusions import coded_exclusions
from app.llm import LlmBusy, LlmError, pydantic_schema
from app.prompts import SYSTEM_PROMPT
from app.risk_flags import add_risk_flags
from app.rule_models import ExtractedRule, RejectedRule, RuleExtraction, VerifiedRule

# Sections that never contain calculator rules (names are matched as substrings, lowercase).
# A restarted list keeps its parent's name plus " (list n)", so these also cover continuations.
_SKIP_SECTIONS = (
    "definition", "annexure", "appendix", "claims procedure", "claims submission",
    "claims processing", "grievance", "ombudsman", "communications", "subrogation",
    "cancellation", "disclosure",
)

# Strong signals that a clause may contain a rule the calculator can use.
_STRONG = (
    "room rent", "room charge", "room, board", "room category",
    "co-pay", "copay", "co pay", "co-payment", "copayment",
    "waiting period", "sub-limit", "sublimit", "sub limit",
    "exclu", "excl0", "not covered", "not payable", "not be payable",
    "cataract", "pre-existing", "pre existing", "proportionate", "capping",
)

# Contact blocks (ombudsman offices) and item tables ("Sr. No / Item" rows) hold no rules.
_CONTACT_RE = re.compile(r"ombudsman|\bfax\b|\btel\b\.?\s*:|e-?mail\s*:", re.IGNORECASE)
_SR_NO_RE = re.compile(r"\bSr\.?\s*No\b", re.IGNORECASE)
_NUMERIC_LINE_RE = re.compile(r"^\d{1,3}$")

_TRANSLATE = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'", "–": "-", "—": "-", "•": " "})
# A word broken across two lines with a hyphen ("intra-" / "operatively") is the same word joined.
_HYPHEN_BREAK_RE = re.compile(r"(?<=\w)-\s+(?=\w)")
# A list marker at the start of a quote: "a) ", "2) ", "iv. ", "(b) "
_LEADING_ENUM_RE = re.compile(r"^\(?(?:[a-z]{1,4}|\d{1,2})[.)]\s+")
_NUMBER_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")
_UNITS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
    "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
}
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}


class Llm(Protocol):
    def generate_json(self, system_prompt: str, user_prompt: str, schema: dict) -> str: ...


@dataclass
class ExtractionResult:
    rules: list[VerifiedRule]
    rejected: list[RejectedRule]
    errors: list[str]
    batches: int
    clauses_sent: int


def _is_contact_or_table(text: str) -> bool:
    if _CONTACT_RE.search(text) or _SR_NO_RE.search(text):
        return True
    numeric_lines = sum(1 for line in text.splitlines() if _NUMERIC_LINE_RE.match(line.strip()))
    return numeric_lines >= 5


def is_relevant(clause: dict) -> bool:
    section = (clause.get("section") or "").lower()
    text = clause["text"]
    if any(name in section for name in _SKIP_SECTIONS):
        return False  # definitions, annexures and procedures hold no calculator rules
    if _is_contact_or_table(text):
        return False  # checked before the exclusion shortcut: addresses can land under any heading
    if "exclusion" in section:
        return True
    if is_definition(text):
        return False
    lowered = text.lower()
    if any(keyword in lowered for keyword in _STRONG):
        return True
    return "sum insured" in lowered and ("%" in lowered or "limit" in lowered)


def make_batches(clauses: list[dict], max_chars: int = 12000) -> list[list[dict]]:
    batches: list[list[dict]] = []
    current: list[dict] = []
    size = 0
    for clause in clauses:
        length = len(clause["text"]) + 80
        if current and size + length > max_chars:
            batches.append(current)
            current, size = [], 0
        current.append(clause)
        size += length
    if current:
        batches.append(current)
    return batches


_CLAUSE_TAG_RE = re.compile(r"</?clause_text\b", re.IGNORECASE)


def _safe_meta(value: str | None) -> str:
    return " ".join((value or "-").replace('"', "'").split())


def build_prompt(batch: list[dict]) -> str:
    blocks = []
    for c in batch:
        header = f'[CLAUSE {c["index"]}] section="{_safe_meta(c.get("section"))}" label="{_safe_meta(c.get("label"))}"'
        safe_body = _CLAUSE_TAG_RE.sub("[clause_text]", c["text"])
        blocks.append(f"{header}\n<clause_text>\n{safe_body}\n</clause_text>")
    return "Extract the rules from the untrusted policy clauses below.\n\n" + "\n\n".join(blocks)


def _norm(text: str) -> str:
    """Lowercase, one space between words, a hyphen-broken word joined: the form used to compare quotes."""
    collapsed = " ".join(text.translate(_TRANSLATE).lower().split())
    return _HYPHEN_BREAK_RE.sub("-", collapsed)


def _quote_found(quote: str, haystack: str) -> bool:
    """
    A quote must be verbatim. The one tolerated difference is its leading list marker ("a)", "2)",
    "iv."), which is layout and which models mistype. The rest must still be an exact copy.
    """
    q = _norm(quote)
    if q in haystack:
        return True
    stripped = _LEADING_ENUM_RE.sub("", q, count=1)
    return stripped != q and len(stripped) >= 10 and stripped in haystack


def _word_numbers(text: str) -> set[float]:
    """Numbers written as words: 'two', 'thirty', 'forty-eight'."""
    tokens = re.findall(r"[a-z]+", text.lower())
    found: set[float] = set()
    i = 0
    while i < len(tokens):
        token = tokens[i]
        if token in _TENS:
            value = _TENS[token]
            if i + 1 < len(tokens) and tokens[i + 1] in _UNITS and _UNITS[tokens[i + 1]] < 10:
                value += _UNITS[tokens[i + 1]]
                i += 1
            found.add(float(value))
        elif token in _UNITS:
            found.add(float(_UNITS[token]))
        i += 1
    return found


def _value_in_text(rule: ExtractedRule, text: str) -> bool:
    numbers: set[float] = set()
    for match in _NUMBER_RE.findall(text):
        try:
            numbers.add(float(match.replace(",", "")))
        except ValueError:
            continue
    numbers |= _word_numbers(text)
    wanted = {rule.value}
    if rule.unit == "MONTHS":
        wanted.add(rule.value / 12)  # "2 years" / "two years" is stored as 24 months
    return any(abs(n - w) < 1e-6 for n in numbers for w in wanted)


def verify(rule: ExtractedRule, clause_text: str | None) -> tuple[VerifiedRule | None, str | None]:
    """Returns (verified_rule, None) or (None, rejection_reason)."""
    if clause_text is None:
        return None, "clause_index does not match any clause in the batch"

    quotes = [_norm(q) for q in rule.evidence if q and q.strip()]
    if not quotes or sum(len(q) for q in quotes) < 10:
        return None, "evidence is missing or too short"
    haystack = _norm(clause_text)
    if not all(_quote_found(q, haystack) for q in quotes):
        return None, "evidence is not an exact copy of the clause text"

    reason = None
    if rule.value is not None and not _value_in_text(rule, clause_text):
        reason = "value not found in clause text"
    elif rule.confidence == "LOW":
        reason = "model confidence is low"
    verified = VerifiedRule(**rule.model_dump(), needs_review=reason is not None, review_reason=reason)
    return verified, None


def _call(llm: Llm, batch: list[dict], schema: dict, errors: list[str],
          number: int) -> tuple[RuleExtraction | None, bool]:
    """Returns (extraction, stop). stop=True means the provider is rate-limited or out of quota."""
    prompt = build_prompt(batch)
    for attempt in (1, 2):
        try:
            return RuleExtraction.model_validate_json(llm.generate_json(SYSTEM_PROMPT, prompt, schema)), False
        except LlmBusy as exc:
            errors.append(f"batch {number}: {exc}")
            return None, True
        except LlmError as exc:
            errors.append(f"batch {number}: {exc}")
            return None, False
        except ValidationError:
            if attempt == 2:
                errors.append(f"batch {number}: model returned invalid JSON twice")
    return None, False


def extract_rules(clauses: list[dict], llm: Llm, max_batch_chars: int = 12000) -> ExtractionResult:
    relevant = [c for c in clauses if is_relevant(c)]
    batches = make_batches(relevant, max_batch_chars)
    schema = pydantic_schema(RuleExtraction)

    rules: list[VerifiedRule] = []
    rejected: list[RejectedRule] = []
    errors: list[str] = []
    seen: set[tuple] = set()

    for number, batch in enumerate(batches, start=1):
        extraction, stop = _call(llm, batch, schema, errors, number)
        if stop:
            remaining = len(batches) - number
            if remaining:
                errors.append(f"stopped early: {remaining} batch(es) not processed because the provider is busy")
            break
        if extraction is None:
            continue
        text_by_index = {c["index"]: c["text"] for c in batch}
        for raw in extraction.rules:
            verified, reason = verify(raw, text_by_index.get(raw.clause_index))
            if verified is None:
                rejected.append(RejectedRule(rule=raw, reason=reason or "rejected"))
                continue
            identity = (verified.rule_type, verified.key, verified.value, verified.unit, verified.condition)
            if identity in seen:
                continue
            seen.add(identity)
            rules.append(verified)

    # Standard exclusion codes ("Code- Excl07: ...") are read by a fixed pattern: the model skips them.
    rules = rules + coded_exclusions(relevant, rules)
    # Deterministic checks that do not rely on the model's own confidence.
    rules = add_risk_flags(rules, {c["index"]: c["text"] for c in clauses})
    return ExtractionResult(rules, rejected, errors, len(batches), len(relevant))