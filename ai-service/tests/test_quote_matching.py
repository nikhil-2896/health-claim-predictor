from app.rule_extractor import _norm, verify
from app.rule_models import ExtractedRule

CLAUSE = (
    "2. Code- Excl02: Specified Disease/Procedure waiting period\n"
    "a) Expenses related to the treatment of the listed Conditions shall be excluded until the expiry of 24 months of\n"
    "continuous coverage after the date of inception of the first policy with us.\n"
    "• Cataract\n"
    "Prosthesis unless necessitated by an accident or required intra-\noperatively."
)


def rule(evidence):
    return ExtractedRule(
        rule_type="SPECIFIC_WAITING", key="cataract", value=24, unit="MONTHS", condition="ALWAYS",
        condition_text=None, clause_index=1, evidence=evidence, confidence="HIGH",
    )


def test_a_word_broken_across_lines_with_a_hyphen_matches_when_the_quote_joins_it():
    verified, reason = verify(rule(["unless necessitated by an accident or required intra-operatively."]), CLAUSE)
    assert verified is not None, reason


def test_a_hyphen_followed_by_a_space_in_the_quote_also_matches():
    verified, reason = verify(rule(["required intra- operatively."]), CLAUSE)
    assert verified is not None, reason


def test_a_mistyped_list_marker_at_the_start_of_a_quote_is_tolerated():
    quote = (
        "2) Expenses related to the treatment of the listed Conditions shall be excluded until the expiry "
        "of 24 months of continuous coverage after the date of inception of the first policy with us."
    )
    verified, reason = verify(rule([quote]), CLAUSE)
    assert verified is not None, reason


def test_the_marker_tolerance_does_not_allow_altered_words():
    quote = (
        "2) Expenses related to the treatment of the listed Conditions shall be excluded until the expiry "
        "of 12 months of continuous coverage"
    )
    verified, reason = verify(rule([quote]), CLAUSE)
    assert verified is None
    assert "exact copy" in reason


def test_a_short_remainder_after_a_marker_is_not_accepted():
    verified, reason = verify(rule(["x) cataract"]), CLAUSE)
    assert verified is None
    assert "exact copy" in reason


def test_an_exact_quote_still_matches():
    verified, reason = verify(rule(["Prosthesis unless necessitated by an accident"]), CLAUSE)
    assert verified is not None, reason


def test_norm_joins_a_word_broken_across_lines_with_a_hyphen():
    assert _norm("required intra-\noperatively") == "required intra-operatively"


def test_norm_leaves_spaced_dashes_alone():
    assert _norm("Zone A - Delhi") == "zone a - delhi"
