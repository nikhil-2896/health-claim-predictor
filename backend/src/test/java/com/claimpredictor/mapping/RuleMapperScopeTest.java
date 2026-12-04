package com.claimpredictor.mapping;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.math.BigDecimal;
import java.util.List;

import org.junit.jupiter.api.Test;

class RuleMapperScopeTest {

    private static final BigDecimal SI = new BigDecimal("500000");

    private static RuleData rule(String type, String key, String value, String unit) {
        return new RuleData(1L, type, key, new BigDecimal(value), unit, "ALWAYS", null, 9L, false);
    }

    private static void assertMoney(String expected, BigDecimal actual) {
        assertEquals(0, new BigDecimal(expected).compareTo(actual), "expected " + expected + " but was " + actual);
    }

    @Test
    void aCoPayThatNamesACoverIsNotAppliedToEveryClaim() {
        MappedRules mapped = RuleMapper.map(
                List.of(rule("COPAY", "worldwide cover", "10", "PERCENT")), SI, "knee replacement", false);
        assertMoney("0", mapped.ruleSet().coPayPercent());
        assertTrue(mapped.notes().stream()
                .anyMatch(n -> n.contains("worldwide cover") && n.contains("not applied")));
    }

    @Test
    void aCoPayWithoutAKeyStillApplies() {
        MappedRules mapped = RuleMapper.map(
                List.of(rule("COPAY", null, "10", "PERCENT")), SI, "knee replacement", false);
        assertMoney("10", mapped.ruleSet().coPayPercent());
    }

    @Test
    void anInitialWaitingPeriodThatNamesACoverIsNotAppliedToEveryClaim() {
        MappedRules mapped = RuleMapper.map(
                List.of(rule("INITIAL_WAITING", "critical illness", "90", "DAYS")), SI, "knee replacement", false);
        assertEquals(0, mapped.ruleSet().initialWaitingDays());
        assertTrue(mapped.notes().stream()
                .anyMatch(n -> n.contains("critical illness") && n.contains("90 days") && n.contains("not applied")));
    }

    @Test
    void anInitialWaitingPeriodWithoutAKeyStillApplies() {
        MappedRules mapped = RuleMapper.map(
                List.of(rule("INITIAL_WAITING", null, "30", "DAYS")), SI, "knee replacement", false);
        assertEquals(30, mapped.ruleSet().initialWaitingDays());
    }

    @Test
    void aBlankKeyCountsAsNoKey() {
        MappedRules mapped = RuleMapper.map(
                List.of(rule("COPAY", "   ", "10", "PERCENT")), SI, "knee replacement", false);
        assertMoney("10", mapped.ruleSet().coPayPercent());
    }

    @Test
    void theKeyedPreExistingWaitingPeriodStillApplies() {
        MappedRules mapped = RuleMapper.map(
                List.of(rule("PRE_EXISTING_WAITING", "pre existing diseases", "48", "MONTHS")),
                SI, "knee replacement", false);
        assertEquals(Integer.valueOf(48), mapped.ruleSet().preExistingWaitingMonths());
    }

    @Test
    void aPreExistingWaitingPeriodThatNamesAnotherCoverIsNotApplied() {
        MappedRules mapped = RuleMapper.map(
                List.of(rule("PRE_EXISTING_WAITING", "critical illness", "3", "MONTHS")),
                SI, "knee replacement", false);
        assertNull(mapped.ruleSet().preExistingWaitingMonths());
        assertTrue(mapped.notes().stream()
                .anyMatch(n -> n.contains("critical illness") && n.contains("not applied")));
    }

    @Test
    void theBasePreExistingWaitingPeriodWinsOverACoverSpecificOne() {
        MappedRules mapped = RuleMapper.map(List.of(
                rule("PRE_EXISTING_WAITING", "critical illness", "48", "MONTHS"),
                rule("PRE_EXISTING_WAITING", "pre existing diseases", "24", "MONTHS")),
                SI, "knee replacement", false);
        assertEquals(Integer.valueOf(24), mapped.ruleSet().preExistingWaitingMonths());
    }

    @Test
    void aPreExistingWaitingPeriodKeyedPedStillApplies() {
        MappedRules mapped = RuleMapper.map(
                List.of(rule("PRE_EXISTING_WAITING", "PED", "36", "MONTHS")), SI, "knee replacement", false);
        assertEquals(Integer.valueOf(36), mapped.ruleSet().preExistingWaitingMonths());
    }
}