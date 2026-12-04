from app.risk_flags import add_risk_flags
from app.rule_models import VerifiedRule


def make(rule_type, key, value, unit, clause_index=1):
    return VerifiedRule(
        rule_type=rule_type, key=key, value=value, unit=unit, condition="ALWAYS",
        condition_text=None, clause_index=clause_index, evidence=["x" * 12], confidence="HIGH",
    )


CATARACT = (
    "After two years from the Period of Insurance Start Date, Our maximum liability arising out of any "
    "Claim for a cataract treatment shall be restricted to up to 10% of the Annual Sum Insured subject "
    "to a maximum of 1 Lakh per eye."
)


def test_a_limit_written_as_lakh_is_added():
    rules = [make("SUBLIMIT", "cataract", 10, "PERCENT_OF_SUM_INSURED")]
    out = add_risk_flags(rules, {1: CATARACT})
    added = [r for r in out if r.value == 100000.0]
    assert len(added) == 1
    assert added[0].unit == "INR"
    assert added[0].key == "cataract"
    assert added[0].needs_review
    assert added[0].evidence == ["1 Lakh"]


def test_crore_and_decimal_lakh_are_understood():
    rules = [make("SUBLIMIT", "transplant", 10, "PERCENT_OF_SUM_INSURED")]
    text = "Transplant cover is up to 10% of the Sum Insured subject to Rs. 1.5 lakhs or 2 crore overall."
    values = sorted(r.value for r in add_risk_flags(rules, {1: text}) if r.rule_type == "SUBLIMIT")
    assert values == [10, 150000.0, 20000000.0]


def test_a_decimal_lakh_amount_never_becomes_one_rupee():
    rules = [make("SUBLIMIT", "cover", 10, "PERCENT_OF_SUM_INSURED")]
    text = "Cover is up to 10% of the Sum Insured subject to Rs. 1.5 lakhs per claim."
    out = add_risk_flags(rules, {1: text})
    assert all(r.value not in (1.0, 1.5) for r in out)
    assert any(r.value == 150000.0 for r in out)


def test_a_rupee_amount_with_decimals_is_read_whole():
    rules = [make("SUBLIMIT", "ambulance", 1, "PERCENT_OF_SUM_INSURED")]
    text = "Ambulance is covered up to 1% of the Sum Insured and up to INR 2500.50 per claim."
    out = add_risk_flags(rules, {1: text})
    assert any(r.value == 2500.5 and r.unit == "INR" for r in out)


def test_the_percentage_is_matched_when_the_policy_says_annual_sum_insured():
    rules = [make("SUBLIMIT", "cataract", 100000, "INR")]
    out = add_risk_flags(rules, {1: CATARACT})
    assert any(r.value == 10.0 and r.unit == "PERCENT_OF_SUM_INSURED" for r in out)


def test_a_limit_that_is_already_present_is_not_added_twice():
    rules = [
        make("SUBLIMIT", "cataract", 10, "PERCENT_OF_SUM_INSURED"),
        make("SUBLIMIT", "cataract", 100000, "INR"),
    ]
    assert len(add_risk_flags(rules, {1: CATARACT})) == 2


def test_a_value_on_an_exclusion_is_cleared():
    out = add_risk_flags([make("EXCLUSION", "refractive error", 7.5, "NONE")], {1: "Refractive error beyond 7.5 dioptres."})
    assert out[0].value is None
    assert out[0].unit == "NONE"