from app.clause_splitter import split_into_clauses

INTRO = "2. Code- Excl02: Specified diseases are excluded until the expiry of 24 months."


def long_clause_pages() -> tuple[list[str], list[str]]:
    items = [f"Disease number {i} with a long descriptive name that fills space" for i in range(60)]
    text = INTRO + "\n" + "\n".join("• " + item for item in items)
    return [text], items


def test_continuation_chunks_repeat_the_clause_opening():
    pages, _ = long_clause_pages()
    clauses = split_into_clauses(pages, max_chars=600)
    assert len(clauses) > 1
    assert all(c["text"].startswith("2. Code- Excl02") for c in clauses)
    assert all(INTRO in c["text"] for c in clauses)


def test_the_first_chunk_is_an_exact_prefix_of_the_original_text():
    pages, _ = long_clause_pages()
    clauses = split_into_clauses(pages, max_chars=600)
    assert pages[0].startswith(clauses[0]["text"])
    assert clauses[0]["text"].startswith("2. Code- Excl02: Specified diseases")


def test_no_chunk_is_longer_than_the_limit():
    pages, _ = long_clause_pages()
    assert all(len(c["text"]) <= 600 for c in split_into_clauses(pages, max_chars=600))


def test_every_list_item_survives_whole():
    pages, items = long_clause_pages()
    joined = "\n".join(c["text"] for c in split_into_clauses(pages, max_chars=600))
    assert all(item in joined for item in items)


def test_a_single_very_long_line_is_cut_at_sentence_boundaries_without_losing_text():
    sentences = [f"Sentence number {i} about coverage." for i in range(200)]
    clauses = split_into_clauses(["5.1 Long clause\n" + " ".join(sentences)], max_chars=500)
    assert len(clauses) > 1
    assert all(len(c["text"]) <= 500 for c in clauses)
    joined = "\n".join(c["text"] for c in clauses)
    assert all(s in joined for s in sentences)


def test_a_short_clause_is_left_alone():
    clauses = split_into_clauses(["4.2 Room rent\nRoom rent is limited to 1% of the sum insured per day."])
    assert len(clauses) == 1
    assert clauses[0]["text"] == "4.2 Room rent\nRoom rent is limited to 1% of the sum insured per day."


INTRO_A = (
    "a) Expenses related to the listed conditions shall be excluded until the expiry of 24 months of\n"
    "continuous coverage after the date of inception of the first policy with us."
)


def test_a_lettered_intro_paragraph_is_repeated_in_every_chunk():
    heading = "2. Code- Excl02: Specified Disease/Procedure waiting period"
    items = [f"• Condition number {i} with a long descriptive name that fills space" for i in range(50)]
    clauses = split_into_clauses([heading + "\n" + INTRO_A + "\n" + "\n".join(items)], max_chars=900)
    assert len(clauses) > 1
    assert all(INTRO_A in c["text"] for c in clauses)
    assert all(len(c["text"]) <= 900 for c in clauses)


def test_a_heading_followed_directly_by_bullets_repeats_only_the_heading():
    items = [f"• Item {i} with a long descriptive name that fills space for the test" for i in range(60)]
    clauses = split_into_clauses(["4. Covered list\n" + "\n".join(items)], max_chars=600)
    assert len(clauses) > 1
    for c in clauses[1:]:
        lines = c["text"].split("\n")
        assert lines[0] == "4. Covered list"
        assert lines[1].startswith("• Item")


def test_without_bullets_the_heading_and_the_sentence_after_it_are_repeated():
    sentences = [f"Condition number {i} is listed here with a long descriptive name." for i in range(60)]
    text = "4. Listed conditions\nThe following conditions are excluded for 24 months:\n" + "\n".join(sentences)
    clauses = split_into_clauses([text], max_chars=600)
    assert len(clauses) > 1
    opening = "4. Listed conditions\nThe following conditions are excluded for 24 months:"
    assert all(c["text"].startswith(opening) for c in clauses)


def test_a_long_intro_is_cut_at_a_line_boundary_and_chunks_stay_within_the_limit():
    intro = [f"Intro line {i} that explains the list that follows in some detail ok." for i in range(30)]
    items = [f"• Item {i} with a long descriptive name that fills space" for i in range(60)]
    clauses = split_into_clauses(["6. Big clause\n" + "\n".join(intro) + "\n" + "\n".join(items)], max_chars=600)
    assert len(clauses) > 2
    assert all(len(c["text"]) <= 600 for c in clauses)