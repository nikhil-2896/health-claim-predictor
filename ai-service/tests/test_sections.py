from app.clause_splitter import is_definition, split_into_clauses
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


def test_numbering_restart_keeps_the_parent_section_name():
    pages = [
        "EXCLUSIONS\n1. Cosmetic surgery is not covered under this policy at any time.\n"
        "2. Obesity treatment is not covered under this policy at any time.\n"
        "3. Dental treatment is not covered under this policy at any time.\n"
        "1. Sterility and infertility treatment is not covered under this policy at any time."
    ]
    clauses = split_into_clauses(pages)
    assert [c["section"] for c in clauses] == ["EXCLUSIONS"] * 3 + ["EXCLUSIONS (list 2)"]


def test_restart_without_any_heading_gets_a_generic_name():
    pages = [
        "1. First clause that is long enough to stand alone.\n"
        "2. Second clause that is long enough to stand alone.\n"
        "3. Third clause that is long enough to stand alone.\n"
        "1. Restarted clause that is long enough to stand alone."
    ]
    clauses = split_into_clauses(pages)
    assert clauses[-1]["section"] == "UNNAMED SECTION 2"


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


def test_unquoted_definitions_become_labelled_clauses():
    pages = [
        "Room Rent means the amount charged by a hospital towards room and boarding.\n"
        "Network Provider means hospitals or health care providers enlisted by us."
    ]
    clauses = split_into_clauses(pages)
    assert [c["label"] for c in clauses] == ["Room Rent", "Network Provider"]


def test_ordinary_sentences_with_the_word_means_are_not_split():
    pages = ["4.2 Room rent\nPlease note this means that room rent is limited to 1% of the sum insured per day."]
    assert len(split_into_clauses(pages)) == 1


def test_is_definition_recognises_both_styles():
    assert is_definition("“Hospital” means any institution established for in-patient care.")
    assert is_definition("Break in Policy means a gap between two policy periods of more than 90 days.")
    assert not is_definition("17. Co-pay: Insured shall bear 10% of the admissible claim.")