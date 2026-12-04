from app.clause_splitter import split_into_clauses


def test_roman_numbered_exclusion_codes_start_their_own_clauses():
    pages = [
        "5. Permanent Exclusions\n"
        "Code- Excl04: Investigation & Evaluation\nExpenses related to investigations that are not part of treatment.\n"
        "iv. Code- Excl07: Change of Gender treatments\nExpenses related to any treatment to change characteristics of the body.\n"
        "v. Code- Excl08: Cosmetic or plastic Surgery\nExpenses for cosmetic or plastic surgery unless for reconstruction after an accident."
    ]
    clauses = split_into_clauses(pages)
    assert [c["label"] for c in clauses] == ["Excl04", "Excl07", "Excl08"]
    assert clauses[0]["text"].startswith("5. Permanent Exclusions")


def test_a_numbered_conditions_list_does_not_swallow_the_codes_that_follow():
    pages = [
        "EXCLUSIONS\n"
        "3. The member has to be 18 years of age or older and conditions apply.\n"
        "4. Body Mass Index (BMI);\n5. greater than or equal to 40 or\n"
        "6. greater than or equal to 35 with co-morbidities:\n• Coronary heart disease\n"
        "iv. Code- Excl07: Change of Gender treatments\nExpenses related to any treatment to change characteristics of the body."
    ]
    clauses = split_into_clauses(pages)
    assert [c["label"] for c in clauses] == ["3", "4", "Excl07"]
    assert "Change of Gender" not in clauses[1]["text"]


def test_the_code_label_is_normalised():
    clauses = split_into_clauses(
        ["Code-EXCL05: Rest Cure, rehabilitation and respite care\nExpenses related to rest cure are not covered."]
    )
    assert [c["label"] for c in clauses] == ["Excl05"]


def test_a_sentence_that_mentions_a_code_is_not_a_heading():
    pages = ["4.2 Notes\nThese conditions apply as described under Code- Excl07: Change of Gender treatments in this policy."]
    assert len(split_into_clauses(pages)) == 1