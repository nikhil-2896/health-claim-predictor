import json

from app.coded_exclusions import REVIEW_REASON, coded_exclusions
from app.rule_extractor import extract_rules
from app.rule_models import VerifiedRule


def clause(index, text, section="EXCLUSIONS UNDER THE POLICY"):
    return {"index": index, "label": None, "section": section, "page": 22, "text": text}


def model_exclusion(clause_index):
    return VerifiedRule(
        rule_type="EXCLUSION", key="something", value=None, unit="NONE", condition="ALWAYS",
        condition_text=None, clause_index=clause_index, evidence=["x" * 12], confidence="HIGH",
    )


def test_a_code_heading_becomes_a_flagged_exclusion():
    text = "iv. Code- Excl07: Change of Gender treatments\nExpenses related to any treatment to change the body."
    rules = coded_exclusions([clause(1, text)], [])
    assert len(rules) == 1
    rule = rules[0]
    assert rule.rule_type == "EXCLUSION"
    assert rule.key == "change of gender treatments"
    assert rule.evidence == ["iv. Code- Excl07: Change of Gender treatments"]
    assert rule.evidence[0] in text
    assert rule.value is None
    assert rule.needs_review
    assert rule.review_reason == REVIEW_REASON


def test_the_exclusion_name_prefix_is_removed():
    text = "ii. Code- Excl05: Exclusion Name: Rest Cure, rehabilitation and respite care\nExpenses related to rest cure."
    assert coded_exclusions([clause(1, text)], [])[0].key == "rest cure, rehabilitation and respite care"


def test_the_name_stops_at_the_second_colon():
    text = "xiv. Code- Excl17: Sterility and Infertility: Expenses related to, sterility and infertility. This includes:"
    assert coded_exclusions([clause(1, text)], [])[0].key == "sterility and infertility"


def test_a_parent_heading_before_the_code_is_skipped():
    text = "5. Permanent Exclusions\nCode- Excl04: Investigation & Evaluation\nExpenses related to investigations."
    rules = coded_exclusions([clause(1, text)], [])
    assert [r.key for r in rules] == ["investigation & evaluation"]
    assert rules[0].evidence == ["Code- Excl04: Investigation & Evaluation"]


def test_waiting_period_codes_are_left_to_the_model():
    clauses = [
        clause(1, "1. Code- Excl01: Pre-Existing Diseases\na) Expenses related to a pre-existing disease."),
        clause(2, "2. Code- Excl02: Specified Disease/Procedure waiting period\na) Expenses related to listed conditions."),
        clause(3, "4. Code- Excl03: 30-day waiting period\na. Expenses related to any illness in 30 days."),
    ]
    assert coded_exclusions(clauses, []) == []


def test_clauses_the_model_already_covered_are_skipped():
    text = "iv. Code- Excl07: Change of Gender treatments\nExpenses related to any treatment to change the body."
    assert coded_exclusions([clause(1, text)], [model_exclusion(1)]) == []


def test_another_chunk_of_a_code_the_model_covered_is_skipped():
    text = "xv. Code- Excl18: Maternity:\nExpenses towards childbirth and miscarriage."
    clauses = [clause(1, text), clause(2, text)]
    assert coded_exclusions(clauses, [model_exclusion(1)]) == []


def test_the_same_code_in_two_uncovered_chunks_gives_one_rule():
    text = "xv. Code- Excl18: Maternity:\nExpenses towards childbirth and miscarriage."
    assert len(coded_exclusions([clause(1, text), clause(2, text)], [])) == 1


def test_a_sentence_that_mentions_a_code_is_not_a_heading():
    text = "These conditions apply as described under Code- Excl07: Change of Gender treatments in this policy."
    assert coded_exclusions([clause(1, text)], []) == []


def test_very_long_names_are_cut_at_a_word():
    text = "Code- Excl12: " + "word " * 80
    key = coded_exclusions([clause(1, text)], [])[0].key
    assert len(key) <= 120
    assert key == key.strip()
    assert key.split(" ")[-1] == "word"


class EmptyLlm:
    def generate_json(self, system_prompt, user_prompt, schema):
        return json.dumps({"rules": []})


def test_extract_rules_adds_coded_exclusions_the_model_missed():
    text = (
        "iv. Code- Excl07: Change of Gender treatments\n"
        "Expenses related to any treatment to change characteristics of the body."
    )
    result = extract_rules([clause(1, text)], EmptyLlm())
    assert [r.key for r in result.rules] == ["change of gender treatments"]
    assert result.rules[0].needs_review