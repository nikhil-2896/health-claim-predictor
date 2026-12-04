from app.risk_flags import add_risk_flags
from app.rule_models import VerifiedRule


def make(rule_type, key, value, unit):
    return VerifiedRule(
        rule_type=rule_type, key=key, value=value, unit=unit, condition="ALWAYS",
        condition_text=None, clause_index=1, evidence=["x" * 12], confidence="HIGH",
    )


def test_copay_that_names_a_cover_is_flagged():
    out = add_risk_flags([make("COPAY", "worldwide cover", 10, "PERCENT")], {1: "text"})
    assert out[0].needs_review
    assert "worldwide cover" in out[0].review_reason
    assert "not to every claim" in out[0].review_reason


def test_copay_without_a_key_is_untouched():
    out = add_risk_flags([make("COPAY", None, 10, "PERCENT")], {1: "text"})
    assert not out[0].needs_review


def test_initial_waiting_that_names_a_cover_is_flagged():
    out = add_risk_flags([make("INITIAL_WAITING", "critical illness", 90, "DAYS")], {1: "text"})
    assert out[0].needs_review
    assert "critical illness" in out[0].review_reason


def test_initial_waiting_without_a_key_is_untouched():
    out = add_risk_flags([make("INITIAL_WAITING", None, 30, "DAYS")], {1: "text"})
    assert not out[0].needs_review


def test_pre_existing_waiting_with_a_key_is_not_flagged():
    out = add_risk_flags([make("PRE_EXISTING_WAITING", "pre existing diseases", 48, "MONTHS")], {1: "text"})
    assert not out[0].needs_review


def test_pre_existing_waiting_that_names_another_cover_is_flagged():
    out = add_risk_flags([make("PRE_EXISTING_WAITING", "critical illness", 3, "MONTHS")], {1: "text"})
    assert out[0].needs_review
    assert "critical illness" in out[0].review_reason
    assert "not to the base policy" in out[0].review_reason


def test_pre_existing_waiting_keyed_ped_is_not_flagged():
    out = add_risk_flags([make("PRE_EXISTING_WAITING", "PED", 36, "MONTHS")], {1: "text"})
    assert not out[0].needs_review


def test_pre_existing_waiting_without_a_key_is_untouched():
    out = add_risk_flags([make("PRE_EXISTING_WAITING", None, 24, "MONTHS")], {1: "text"})
    assert not out[0].needs_review