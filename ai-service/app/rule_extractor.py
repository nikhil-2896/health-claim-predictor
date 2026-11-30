import re
from dataclasses import dataclass
from typing import Protocol

from pydantic import ValidationError

from app.llm import LlmBusy, LlmError, pydantic_schema
from app.risk_flags import add_risk_flags
from app.rule_models import ExtractedRule, RejectedRule, RuleExtraction, VerifiedRule

SYSTEM_PROMPT = """You extract structured rules from an Indian health insurance policy wording so that a claim calculator can use them.

Rules for you:
- Use ONLY the clauses provided. Never use outside knowledge and never guess. The section name shown with each clause is only a hint and can be wrong: decide from the clause text.
- Extract only these rule types: ROOM_RENT_CAP, COPAY, INITIAL_WAITING, SPECIFIC_WAITING, PRE_EXISTING_WAITING, SUBLIMIT, EXCLUSION. Ignore everything else (bonuses, claim procedures, definitions, addresses, lists of covered procedures).
- One rule per fact. A clause that lists several diseases or treatments gets one rule per list item.
- "evidence" is a list of quotes. Each quote must be an exact, contiguous copy (max 300 characters) of text from the clause. Never paraphrase. For a list item give two quotes: the sentence that introduces the list, then the list item.
- "clause_index" is the number n in [CLAUSE n] of the clause the rule comes from.
- "value" is the number as written. If the amount is "as per Schedule" or not stated, use null.
- "unit": INR, INR_PER_DAY, PERCENT (a percentage of the admissible claim, such as co-pay), PERCENT_OF_SUM_INSURED, PERCENT_OF_SUM_INSURED_PER_DAY, DAYS, MONTHS, or NONE (for exclusions).
- Waiting periods: convert years to MONTHS (2 years = 24).
- ROOM_RENT_CAP: a limit per day on room rent, room/boarding/nursing charges or ICU charges. Use key "room" or "icu". A total limit per illness or policy period is a SUBLIMIT instead.
- SPECIFIC_WAITING: a disease or treatment that is not covered during the first N days, months or years. Do not also return an EXCLUSION for it.
- EXCLUSION: a treatment, disease or cost the policy never pays for, based on wording in the clause itself. A bare list of procedure names with no wording about exclusion or non-payment is NOT an exclusion.
- COPAY: the percentage of the admissible claim that the INSURED must pay. If a clause states the percentage the INSURER pays by plan or location, return COPAY with value = 100 minus that percentage, condition OTHER, and describe the plan or location in condition_text.
- "key": the treatment, disease or room type the rule applies to, in lowercase (for example "cataract", "diabetes and related complications"). null if it applies to the whole policy.
- "condition": when the rule applies: ALWAYS, NON_NETWORK_HOSPITAL, NETWORK_HOSPITAL, or OTHER (then explain in condition_text).
- "confidence": HIGH if the clause states it explicitly, MEDIUM if you had to interpret the wording, LOW if unsure.
- If a clause contains no relevant rule, return nothing for it. An empty list is a valid answer."""

# Sections that never contain calculator rules (names are matched as substrings, lowercase).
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
    "exclu", "not covered", "not payable", "not be payable",
    "cataract", "pre-existing", "pre existing", "proportionate", "capping",
)

_TRANSLATE = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'", "–": "-", "—": "-", "•": " "})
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


def is_relevant(clause: dict) -> bool:
    section = (clause.get("section") or "").lower()
    if any(name in section for name in _SKIP_SECTIONS):
        return False  # definitions, annexures and procedures hold no calculator rules
    if "exclusion" in section:
        return True
    text = clause["text"].lower()
    if any(keyword in text for keyword in _STRONG):
        return True
    return "sum insured" in text and ("%" in text or "limit" in text)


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


def build_prompt(batch: list[dict]) -> str:
    blocks = []
    for c in batch:
        header = f'[CLAUSE {c["index"]}] section="{c.get("section") or "-"}" label="{c.get("label") or "-"}"'
        blocks.append(f"{header}\n{c['text']}")
    return "Extract the rules from these clauses.\n\n" + "\n\n".join(blocks)


def _norm(text: str) -> str:
    return " ".join(text.translate(_TRANSLATE).lower().split())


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
    if any(q not in haystack for q in quotes):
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

    # Deterministic checks that do not rely on the model's own confidence.
    rules = add_risk_flags(rules, {c["index"]: c["text"] for c in clauses})
    return ExtractionResult(rules, rejected, errors, len(batches), len(relevant))