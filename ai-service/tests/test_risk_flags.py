import json

from app.risk_flags import add_risk_flags
from app.rule_extractor import extract_rules
from app.rule_models import VerifiedRule


def make(rule_type, key, value, unit, clause_index, **overrides):
    base = dict(
        rule_type=rule_type, key=key, value=value, unit=unit, condition="ALWAYS",
        condition_text=None, clause_index=clause_index, evidence=["x" * 12], confidence="HIGH",
    )
    base.update(overrides)
    return VerifiedRule(**base)


def test_exclusion_with_exception_is_flagged():
    rules = [make("EXCLUSION", "dental treatment", None, "NONE", 1)]
    out = add_risk_flags(rules, {1: "15. Dental treatment of any kind unless required as a result of an accident."})
    assert out[0].needs_review
    assert "unless" in out[0].review_reason


def test_exclusion_without_exception_is_untouched():
    rules = [make("EXCLUSION", "obesity", None, "NONE", 1)]
    out = add_risk_flags(rules, {1: "37. Treatment for obesity, weight reduction or weight management."})
    assert not out[0].needs_review


def test_missing_percentage_limit_is_added_for_review():
    text = (
        "Ayurvedic Treatment covered up to maximum 15% of Sum Insured per Policy Period "
        "up to a maximum of INR 20000 subject to treatment."
    )
    rules = [make("SUBLIMIT", "ayurvedic medicine", 20000, "INR", 4)]
    out = add_risk_flags(rules, {4: text})
    assert len(out) == 2
    added = out[1]
    assert added.value == 15.0
    assert added.unit == "PERCENT_OF_SUM_INSURED"
    assert added.key == "ayurvedic medicine"
    assert added.needs_review
    assert added.evidence == ["15% of Sum Insured"]


def test_figures_already_covered_by_any_rule_in_the_clause_are_not_duplicated():
    text = (
        "Room expenses are covered up to 1% of the Sum Insured per day and ICU up to 2% of the "
        "Sum Insured per day. Total restricted to 25% of the Sum Insured per illness."
    )
    rules = [
        make("ROOM_RENT_CAP", "room", 1, "PERCENT_OF_SUM_INSURED_PER_DAY", 3),
        make("ROOM_RENT_CAP", "icu", 2, "PERCENT_OF_SUM_INSURED_PER_DAY", 3),
        make("SUBLIMIT", "room and icu", 25, "PERCENT_OF_SUM_INSURED", 3),
    ]
    assert len(add_risk_flags(rules, {3: text})) == 3


def test_clause_with_several_different_sublimit_keys_is_not_completed():
    text = "Ambulance up to INR 1500. Check-up up to INR 2500 or 15% of Sum Insured."
    rules = [
        make("SUBLIMIT", "ambulance", 1500, "INR", 5),
        make("SUBLIMIT", "check-up", 2500, "INR", 5),
    ]
    assert len(add_risk_flags(rules, {5: text})) == 2


class FakeLlm:
    def __init__(self, rules):
        self.rules = rules

    def generate_json(self, system_prompt, user_prompt, schema):
        return json.dumps({"rules": self.rules})


def test_extract_rules_applies_risk_flags():
    clause = {
        "index": 3, "label": "15", "section": "EXCLUSIONS", "page": 11,
        "text": "15. Dental treatment or surgery of any kind unless required as a result of accidental bodily injury.",
    }
    llm = FakeLlm([dict(
        rule_type="EXCLUSION", key="dental treatment", value=None, unit="NONE", condition="ALWAYS",
        condition_text=None, clause_index=3, evidence=["Dental treatment or surgery of any kind"],
        confidence="HIGH",
    )])
    result = extract_rules([clause], llm)
    assert len(result.rules) == 1
    assert result.rules[0].needs_review
    assert "unless" in result.rules[0].review_reason