from app.clause_splitter import split_into_clauses
from app.pdf_extract import clean_pages, find_scanned_pages


def test_splits_at_numbered_headings():
    pages = [
        "1. Definitions\nIn this policy the following words apply.\n"
        "4.2 Room rent\nRoom rent is limited to 1% of the sum insured per day for a normal room.\n"
        "4.3 Co-payment\nThe insured shall bear 10% of every admissible claim."
    ]
    clauses = split_into_clauses(pages)
    assert [c["label"] for c in clauses] == ["1", "4.2", "4.3"]


def test_heading_only_parent_is_merged_into_first_child():
    pages = ["4. Exclusions\n4.1 Cosmetic surgery is not covered under this policy at any time."]
    clauses = split_into_clauses(pages)
    assert len(clauses) == 1
    assert clauses[0]["label"] == "4.1"
    assert "Exclusions" in clauses[0]["text"]


def test_short_sibling_clause_stays_separate():
    pages = ["6. Treatment outside India.\n7. Epidemics recognized by WHO or the Indian government."]
    clauses = split_into_clauses(pages)
    assert [c["label"] for c in clauses] == ["6", "7"]


def test_numbers_inside_sentences_are_not_headings():
    pages = [
        "4.2 Waiting period\nCataract surgery has a waiting period of\n"
        "24 months from the policy start date."
    ]
    assert len(split_into_clauses(pages)) == 1


def test_quoted_terms_become_labelled_definitions():
    pages = [
        "“Hospital” means any institution established for in-patient care.\n"
        "“Illness” means a sickness or injury requiring treatment."
    ]
    clauses = split_into_clauses(pages)
    assert [c["label"] for c in clauses] == ["Hospital", "Illness"]


def test_section_headings_are_tracked():
    pages = [
        "BENEFITS COVERED\n1. Room rent is covered up to the limit mentioned in the schedule.\n"
        "EXCLUSIONS\n1. Cosmetic surgery is not covered under this policy at any time."
    ]
    clauses = split_into_clauses(pages)
    assert [(c["section"], c["label"]) for c in clauses] == [
        ("BENEFITS COVERED", "1"),
        ("EXCLUSIONS", "1"),
    ]


def test_long_clause_is_cut_at_sentence_boundaries():
    body = " ".join(f"Sentence number {i} about coverage." for i in range(200))
    clauses = split_into_clauses(["5.1 Long clause\n" + body], max_chars=500)
    assert len(clauses) > 1
    assert all(len(c["text"]) <= 500 for c in clauses)
    assert [c["index"] for c in clauses] == list(range(1, len(clauses) + 1))


def test_repeated_headers_and_page_numbers_are_removed():
    pages = [
        f"ACME Health Insurance Ltd\nSection {i}\nPage {i} of 10\nSome real text on page {i}."
        for i in range(1, 11)
    ]
    cleaned = clean_pages(pages)
    assert all("ACME" not in p for p in cleaned)
    assert all("Page" not in p for p in cleaned)
    assert "Some real text on page 3." in cleaned[2]


def test_bullet_glyphs_and_stray_marks_are_cleaned():
    pages = ["\uf0b7\nRoom charges are covered\nI\n\uf0a7 Nursing charges are covered"]
    cleaned = clean_pages(pages)
    assert cleaned[0] == "• Room charges are covered\n• Nursing charges are covered"


def test_pages_without_text_are_reported_as_scanned():
    assert find_scanned_pages(["x" * 100, "", "   ", "y" * 100]) == [2, 3]