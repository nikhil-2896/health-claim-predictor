import re

from app.rule_models import VerifiedRule

# Words that signal an exception or waiver. An exclusion with one of them may not always apply.
_EXCEPTION_RE = re.compile(
    r"\b(unless|except|however|provided that|save for|other than)\b", re.IGNORECASE
)
_PCT_SI_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%\s*of\s*(?:the\s*)?(?:annual\s*)?sum\s*insured", re.IGNORECASE)
# "INR 25,000", "Rs. 2500.50", "₹ 1,50,000": the number may have a decimal part
_INR_RE = re.compile(r"(?:\bINR|\bRs\.?|₹)\s*(\d[\d,]*(?:\.\d+)?)", re.IGNORECASE)
# When an Indian number word follows ("Rs. 1.5 lakhs"), the amount is read by _INDIAN_RE instead
_LAKH_AFTER_RE = re.compile(r"^\s*(?:lakhs?|lacs?|crores?)\b", re.IGNORECASE)
# "1 Lakh", "1.5 lakhs", "2 crore", "Rs. 5 lakh": Indian number words written next to the amount
_INDIAN_RE = re.compile(r"(?:(?:\bINR|\bRs\.?|₹)\s*)?(\d+(?:\.\d+)?)\s*(lakhs?|lacs?|crores?)\b", re.IGNORECASE)
_INDIAN_FACTOR = {"lakh": 100_000.0, "lac": 100_000.0, "crore": 10_000_000.0}

# A co-pay or an initial waiting period that names a specific cover or benefit is not policy-wide.
_POLICY_WIDE_TYPES = {"COPAY", "INITIAL_WAITING"}
# A pre-existing waiting period is about pre-existing diseases: a key naming anything else
# (for example "critical illness") means it belongs to another cover.
_PRE_EXISTING_KEY_RE = re.compile(r"pre[\s\-]*exist|\bped\b", re.IGNORECASE)


def _append_reason(rule: VerifiedRule, reason: str) -> VerifiedRule:
    combined = f"{rule.review_reason}; {reason}" if rule.review_reason else reason
    return rule.model_copy(update={"needs_review": True, "review_reason": combined})


def _figures(text: str) -> list[tuple[float, str, str]]:
    """(value, unit, exact matched text) for every '% of sum insured' and money amount in the text."""
    found: list[tuple[float, str, str]] = []
    for match in _PCT_SI_RE.finditer(text):
        found.append((float(match.group(1)), "PERCENT_OF_SUM_INSURED", match.group(0)))
    for match in _INR_RE.finditer(text):
        if _LAKH_AFTER_RE.match(text[match.end():]):
            continue  # "Rs. 1.5 lakhs" is read below as 150000, never as Rs. 1.5
        try:
            found.append((float(match.group(1).replace(",", "")), "INR", match.group(0)))
        except ValueError:
            continue
    for match in _INDIAN_RE.finditer(text):
        word = match.group(2).lower().rstrip("s")
        found.append((float(match.group(1)) * _INDIAN_FACTOR[word], "INR", match.group(0)))
    return found


def add_risk_flags(rules: list[VerifiedRule], clause_text_by_index: dict[int, str]) -> list[VerifiedRule]:
    """
    Deterministic checks that do not depend on the model's own confidence:
    1. COPAY and INITIAL_WAITING rules that name a specific cover or benefit, and a
       PRE_EXISTING_WAITING rule whose key names something other than pre-existing diseases,
       are flagged: they must not be applied to every claim.
    2. EXCLUSION rules whose clause contains exception wording are flagged for review, and a value
       attached to an exclusion (which means nothing) is cleared.
    3. When a clause states a '% of sum insured' or money limit (including 'N lakh' / 'N crore')
       that no rule covers, the missing limit is added (flagged), because the policy pays the
       lower of the limits. The added rule's evidence is the exact text matched in the clause.
    """
    flagged: list[VerifiedRule] = []
    for rule in rules:
        key = rule.key.strip() if rule.key else ""
        if rule.rule_type in _POLICY_WIDE_TYPES and key:
            rule = _append_reason(
                rule,
                f"names '{key}', so it applies to that cover or benefit only, not to every claim",
            )
        if rule.rule_type == "PRE_EXISTING_WAITING" and key and not _PRE_EXISTING_KEY_RE.search(key):
            rule = _append_reason(
                rule,
                f"names '{key}', so it applies to that cover or benefit only, not to the base policy",
            )
        if rule.rule_type == "EXCLUSION":
            if rule.value is not None:
                rule = rule.model_copy(update={"value": None, "unit": "NONE"})
            match = _EXCEPTION_RE.search(clause_text_by_index.get(rule.clause_index, ""))
            if match:
                rule = _append_reason(
                    rule,
                    f"clause contains an exception ('{match.group(1).lower()}'): the exclusion may not always apply",
                )
        flagged.append(rule)

    by_clause: dict[int, list[VerifiedRule]] = {}
    for rule in rules:
        by_clause.setdefault(rule.clause_index, []).append(rule)

    extras: list[VerifiedRule] = []
    for clause_index, group in by_clause.items():
        sublimits = [r for r in group if r.rule_type == "SUBLIMIT"]
        if not sublimits or len({r.key for r in sublimits}) != 1:
            continue  # no limit rule, or several different benefits in one clause: leave it to the reviewer
        covered = {round(r.value, 6) for r in group if r.value is not None}
        template = sublimits[0]
        for value, unit, quote in _figures(clause_text_by_index.get(clause_index, "")):
            if round(value, 6) in covered:
                continue
            covered.add(round(value, 6))
            extras.append(
                VerifiedRule(
                    rule_type="SUBLIMIT",
                    key=template.key,
                    value=value,
                    unit=unit,
                    condition=template.condition,
                    condition_text=template.condition_text,
                    clause_index=clause_index,
                    evidence=[quote],
                    confidence="MEDIUM",
                    needs_review=True,
                    review_reason="added by pattern match: the clause states another limit; the lower of the limits applies",
                )
            )
    return flagged + extras