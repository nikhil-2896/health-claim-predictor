from app.rule_extractor import is_relevant


def clause(text, section=None):
    return {"index": 1, "label": None, "section": section, "page": 1, "text": text}


def test_unquoted_definition_is_not_relevant_even_with_a_keyword():
    assert not is_relevant(clause("Room Rent means the amount charged by a hospital towards room and boarding."))


def test_a_sentence_that_merely_contains_means_is_still_relevant():
    assert is_relevant(clause("Please note this means that room rent is limited to 1% of the sum insured per day."))


def test_ombudsman_addresses_are_not_relevant_even_in_exclusion_sections():
    text = "Office of the Insurance Ombudsman, S.C.O. No. 101, 102 & 103,\nPunjab, Chandigarh"
    assert not is_relevant(clause(text, "EXCLUSIONS UNDER THE POLICY"))


def test_item_tables_are_not_relevant():
    rows = "\n".join(f"{i}\nITEM NUMBER {i} room charges" for i in range(1, 8))
    assert not is_relevant(clause("List II- Items that are to be subsumed into Room Charges\nSr. No\nItem\n" + rows))


def test_exclusion_codes_are_a_strong_signal():
    assert is_relevant(clause("Code- Excl05: Obesity/Weight control\nExpenses related to weight control.", "UNNAMED SECTION 6"))


def test_a_list_that_restarts_under_exclusions_stays_relevant():
    assert is_relevant(clause("Hearing aids and spectacles.", "EXCLUSIONS UNDER THE POLICY (list 2)"))


def test_annexure_lists_stay_skipped_after_a_restart():
    assert not is_relevant(clause("1. Stapedectomy is excluded when not medically necessary.", "Annexure A - Day Care List (list 2)"))