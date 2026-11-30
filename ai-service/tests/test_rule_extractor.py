import json

from app.llm import LlmError
from app.rule_extractor import extract_rules, is_relevant, make_batches

COPAY_CLAUSE = {
    "index": 1,
    "label": "17",
    "section": "BENEFITS",
    "page": 8,
    "text": "17. Co-pay: For all admissible claims in non-network hospitals, "
    "Insured shall bear 10% of the admissible claim amount.",
}
DEFINITION_CLAUSE = {
    "index": 2,
    "label": "Hospital",
    "section": None,
    "page": 1,
    "text": "“Hospital” means any institution established for in-patient care.",
}
LIST_CLAUSE = {
    "index": 9,
    "label": "4",
    "section": "EXCLUSIONS",
    "page": 10,
    "text": "4. Exclusions applicable to first two years of cover from commencement of the Policy, "
    "from the following Diseases / Illness:\nCataract\nBenign Prostatic Hypertrophy\n"
    "Diabetes and related complications",
}


def rule(**overrides):
    base = dict(
        rule_type="COPAY",
        key=None,
        value=10,
        unit="PERCENT",
        condition="NON_NETWORK_HOSPITAL",
        condition_text=None,
        clause_index=1,
        evidence=["Insured shall bear 10% of the admissible claim amount"],
        confidence="HIGH",
    )
    base.update(overrides)
    return base


class FakeLlm:
    def __init__(self, rules):
        self.rules = rules
        self.calls = 0

    def generate_json(self, system_prompt, user_prompt, schema):
        self.calls += 1
        return json.dumps({"rules": self.rules})


class BoomLlm:
    def generate_json(self, system_prompt, user_prompt, schema):
        raise LlmError("boom")


class BadJsonLlm:
    def __init__(self):
        self.calls = 0

    def generate_json(self, system_prompt, user_prompt, schema):
        self.calls += 1
        return "this is not json"


def test_relevance_filter_keeps_rule_clauses_and_drops_definitions():
    assert is_relevant(COPAY_CLAUSE)
    assert not is_relevant(DEFINITION_CLAUSE)


def test_valid_rule_is_accepted():
    result = extract_rules([COPAY_CLAUSE, DEFINITION_CLAUSE], FakeLlm([rule()]))
    assert result.clauses_sent == 1
    assert len(result.rules) == 1
    assert not result.rules[0].needs_review
    assert result.rejected == []


def test_fabricated_evidence_is_rejected():
    llm = FakeLlm([rule(evidence=["The insured pays 50% of every claim always"])])
    result = extract_rules([COPAY_CLAUSE], llm)
    assert result.rules == []
    assert "evidence" in result.rejected[0].reason


def test_unknown_clause_index_is_rejected():
    result = extract_rules([COPAY_CLAUSE], FakeLlm([rule(clause_index=99)]))
    assert result.rules == []
    assert "clause_index" in result.rejected[0].reason


def test_empty_evidence_is_rejected():
    result = extract_rules([COPAY_CLAUSE], FakeLlm([rule(evidence=[])]))
    assert result.rules == []
    assert "evidence" in result.rejected[0].reason


def test_value_missing_from_clause_is_flagged_for_review():
    result = extract_rules([COPAY_CLAUSE], FakeLlm([rule(value=20)]))
    assert len(result.rules) == 1
    assert result.rules[0].needs_review
    assert result.rules[0].review_reason == "value not found in clause text"


def test_curly_quotes_do_not_break_evidence_matching():
    clause = {
        "index": 5, "label": "9", "section": None, "page": 2,
        "text": "9. Co-pay: Insured’s share is 10% of the claim.",
    }
    llm = FakeLlm([rule(clause_index=5, evidence=["Insured's share is 10% of the claim."])])
    result = extract_rules([clause], llm)
    assert len(result.rules) == 1


def test_years_converted_to_months_are_not_flagged():
    clause = {
        "index": 7, "label": "4.2", "section": None, "page": 3,
        "text": "Cataract has a waiting period of 2 years from policy start.",
    }
    llm = FakeLlm([rule(
        rule_type="SPECIFIC_WAITING", key="cataract", value=24, unit="MONTHS",
        condition="ALWAYS", clause_index=7,
        evidence=["Cataract has a waiting period of 2 years"],
    )])
    result = extract_rules([clause], llm)
    assert len(result.rules) == 1
    assert not result.rules[0].needs_review


def test_number_words_are_understood_by_the_value_check():
    clause = {
        "index": 8, "label": "4.3", "section": None, "page": 3,
        "text": "Cataract has a waiting period of two years from policy start.",
    }
    llm = FakeLlm([rule(
        rule_type="SPECIFIC_WAITING", key="cataract", value=24, unit="MONTHS",
        condition="ALWAYS", clause_index=8,
        evidence=["Cataract has a waiting period of two years"],
    )])
    result = extract_rules([clause], llm)
    assert len(result.rules) == 1
    assert not result.rules[0].needs_review


def test_list_item_with_two_quotes_is_accepted():
    llm = FakeLlm([rule(
        rule_type="SPECIFIC_WAITING", key="diabetes and related complications", value=24,
        unit="MONTHS", condition="ALWAYS", clause_index=9,
        evidence=[
            "Exclusions applicable to first two years of cover from commencement of the Policy",
            "Diabetes and related complications",
        ],
    )])
    result = extract_rules([LIST_CLAUSE], llm)
    assert len(result.rules) == 1
    assert not result.rules[0].needs_review


def test_list_item_is_rejected_when_one_quote_is_not_in_the_clause():
    llm = FakeLlm([rule(
        rule_type="SPECIFIC_WAITING", key="heart disease", value=24, unit="MONTHS",
        condition="ALWAYS", clause_index=9,
        evidence=[
            "Exclusions applicable to first two years of cover from commencement of the Policy",
            "Heart disease",
        ],
    )])
    result = extract_rules([LIST_CLAUSE], llm)
    assert result.rules == []
    assert len(result.rejected) == 1


def test_duplicate_rules_are_merged():
    result = extract_rules([COPAY_CLAUSE], FakeLlm([rule(), rule()]))
    assert len(result.rules) == 1


def test_batches_split_by_size_and_keep_every_clause_once():
    clauses = [{"index": i, "label": None, "section": None, "page": 1, "text": "x" * 600} for i in range(5)]
    batches = make_batches(clauses, max_chars=1500)
    assert len(batches) > 1
    assert sorted(c["index"] for b in batches for c in b) == list(range(5))


def test_llm_failure_is_recorded_not_raised():
    result = extract_rules([COPAY_CLAUSE], BoomLlm())
    assert result.rules == []
    assert result.batches == 1
    assert len(result.errors) == 1


def test_invalid_json_is_retried_once_then_recorded():
    llm = BadJsonLlm()
    result = extract_rules([COPAY_CLAUSE], llm)
    assert llm.calls == 2
    assert len(result.errors) == 1