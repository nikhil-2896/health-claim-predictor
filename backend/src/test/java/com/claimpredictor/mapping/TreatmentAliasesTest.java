package com.claimpredictor.mapping;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Set;

import org.junit.jupiter.api.Test;

class TreatmentAliasesTest {

    @Test
    void trailingTreatmentWordIsDropped() {
        assertTrue(TreatmentAliases.of("cataract treatment").contains("cataract"));
        assertTrue(TreatmentAliases.of("ambulance expenses").contains("ambulance"));
    }

    @Test
    void relatedComplicationsIsNotAnAlias() {
        assertEquals(Set.of("diabetes"), TreatmentAliases.of("diabetes and related complications"));
    }

    @Test
    void listsAreSplitIntoSeparateAliases() {
        Set<String> aliases = TreatmentAliases.of("hypertension, heart disease and related complications");
        assertTrue(aliases.contains("hypertension"));
        assertTrue(aliases.contains("heart disease"));
        assertFalse(aliases.contains("related complications"));
    }

    @Test
    void includingStartsANewAlias() {
        Set<String> aliases = TreatmentAliases.of("chronic renal failure including dialysis");
        assertTrue(aliases.contains("chronic renal failure"));
        assertTrue(aliases.contains("dialysis"));
    }

    @Test
    void genericWordsAloneAreDropped() {
        assertEquals(Set.of("dental"), TreatmentAliases.of("dental treatment or surgery"));
    }

    @Test
    void textAfterAnExceptionWordIsIgnoredAndLeadingPhrasesAreStripped() {
        assertTrue(TreatmentAliases.of("surgery for prolapsed intervertebral disc unless arising from accident")
                .contains("prolapsed intervertebral disc"));
    }

    @Test
    void mixedSeparatorsAreHandled() {
        Set<String> aliases = TreatmentAliases.of(
                "non infective arthritis, treatment of spondylosis / spondylitis, gout & rheumatism");
        assertTrue(aliases.contains("spondylosis"));
        assertTrue(aliases.contains("spondylitis"));
        assertTrue(aliases.contains("gout"));
        assertTrue(aliases.contains("rheumatism"));
    }

    @Test
    void expenseHeadsAreCategoriesNotTreatments() {
        assertTrue(TreatmentAliases.isExpenseCategory("room, board & nursing expenses including icu"));
        assertTrue(TreatmentAliases.isExpenseCategory(
                "medical practitioner, surgeon, anesthetist, consultants, and specialists fees"));
        assertFalse(TreatmentAliases.isExpenseCategory("cataract treatment"));
        assertFalse(TreatmentAliases.isExpenseCategory("ambulance expenses"));
    }

    @Test
    void normalizeLowercasesTrimsAndCollapsesSpaces() {
        assertEquals("cataract surgery", TreatmentAliases.normalize("  Cataract   Surgery "));
        assertEquals("", TreatmentAliases.normalize(null));
    }
}