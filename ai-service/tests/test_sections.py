from app.clause_splitter import split_into_clauses
from app.rule_extractor import is_relevant


def clause(text, section=None):
    return {"index": 1, "label": None, "section": section, "page": 1, "text": text}


def test_annexure_heading_starts_a_new_section():
    pages = [
        "EXCLUSIONS\n1. Cosmetic surgery is not covered under this policy at any time.\n"
        "Annexure A - Day Care List\n1. Stapedectomy performed as a day care procedure in hospital."
    ]
    clauses = split_into_clauses(pages)
    assert clauses[-1]["section"] == "Annexure A - Day Care List"


def test_known_administrative_heading_starts_a_new_section():
    pages = [
        "EXCLUSIONS\n1. Cosmetic surgery is not covered under this policy at any time.\n"
        "Cumulative Bonus\n1. In case of no claim the cumulative bonus will be added to the sum insured."
    ]
    clauses = split_into_clauses(pages)
    assert clauses[-1]["section"] == "Cumulative Bonus"


def test_numbering_restart_starts_a_new_section():
    pages = [
        "EXCLUSIONS\n1. Cosmetic surgery is not covered under this policy at any time.\n"
        "2. Obesity treatment is not covered under this policy at any time.\n"
        "3. Dental treatment is not covered under this policy at any time.\n"
        "1. The cumulative bonus is added to the sum insured every claim free year."
    ]
    clauses = split_into_clauses(pages)
    assert [c["section"] for c in clauses] == ["EXCLUSIONS"] * 3 + ["UNNAMED SECTION 1"]


def test_list_items_in_clause_text_are_not_treated_as_headings():
    pages = [
        "EXCLUSIONS\n4. Exclusions applicable to first two years of cover from the following Diseases:\n"
        "Cataract\nBenign Prostatic Hypertrophy\nDiabetes and related complications\n"
        "Chronic Renal failure including dialysis"
    ]
    clauses = split_into_clauses(pages)
    assert len(clauses) == 1
    assert clauses[0]["section"] == "EXCLUSIONS"


def test_annexure_and_claims_sections_are_not_relevant():
    assert not is_relevant(clause("1. Stapedectomy is excluded when not medically necessary.", "Annexure A - Day Care List"))
    assert not is_relevant(clause("Claims must be filed within 30 days of discharge.", "Claims Procedures"))


def test_clause_in_unnamed_section_needs_a_keyword():
    assert not is_relevant(clause("The cumulative bonus is added every claim free year.", "UNNAMED SECTION 1"))
    assert is_relevant(clause("Room rent is limited to 1% of the sum insured per day.", "UNNAMED SECTION 1"))