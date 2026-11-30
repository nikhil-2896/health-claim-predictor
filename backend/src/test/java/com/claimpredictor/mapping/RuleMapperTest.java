package com.claimpredictor.mapping;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.math.BigDecimal;
import java.util.List;

import org.junit.jupiter.api.Test;

class RuleMapperTest {

    private static final BigDecimal SI = new BigDecimal("500000");

    private static RuleData rule(String type, String key, String value, String unit, String condition, Long clause) {
        return rule(type, key, value, unit, condition, clause, false);
    }

    private static RuleData rule(String type, String key, String value, String unit, String condition, Long clause,
                                 boolean exception) {
        return new RuleData(1L, type, key, value == null ? null : new BigDecimal(value), unit, condition, null,
                clause, exception);
    }

    private static void assertMoney(String expected, BigDecimal actual) {
        assertEquals(0, new BigDecimal(expected).compareTo(actual), "expected " + expected + " but was " + actual);
    }

    @Test
    void roomRentPercentOfSumInsuredBecomesAnAmountPerDay() {
        MappedRules mapped = RuleMapper.map(
                List.of(rule("ROOM_RENT_CAP", "room", "1", "PERCENT_OF_SUM_INSURED_PER_DAY", "ALWAYS", 53L)),
                SI, "knee replacement", false);
        assertMoney("5000", mapped.ruleSet().roomRentCapPerDay());
        assertEquals(Long.valueOf(53), mapped.ruleSet().sourceClauseIds().get("ROOM_RENT_CAP"));
        assertFalse(mapped.ruleSet().proportionateDeduction());
    }

    @Test
    void icuLimitIsNotUsedAsTheRoomLimitButIsExplained() {
        MappedRules mapped = RuleMapper.map(List.of(
                rule("ROOM_RENT_CAP", "room", "1", "PERCENT_OF_SUM_INSURED_PER_DAY", "ALWAYS", 53L),
                rule("ROOM_RENT_CAP", "icu", "2", "PERCENT_OF_SUM_INSURED_PER_DAY", "ALWAYS", 53L)),
                SI, "knee replacement", false);
        assertMoney("5000", mapped.ruleSet().roomRentCapPerDay());
        assertTrue(mapped.notes().stream().anyMatch(n -> n.contains("ICU")));
    }

    @Test
    void proportionateDeductionRuleTurnsTheFlagOn() {
        MappedRules mapped = RuleMapper.map(
                List.of(rule("PROPORTIONATE_DEDUCTION", null, null, "NONE", "ALWAYS", 54L)),
                SI, "knee replacement", false);
        assertTrue(mapped.ruleSet().proportionateDeduction());
    }

    @Test
    void lowerOfPercentageAndAmountLimitIsUsed() {
        List<RuleData> rules = List.of(
                rule("SUBLIMIT", "cataract treatment", "15", "PERCENT_OF_SUM_INSURED", "ALWAYS", 56L),
                rule("SUBLIMIT", "cataract treatment", "25000", "INR", "OTHER", 57L));

        MappedRules mapped = RuleMapper.map(rules, SI, "cataract", false);
        assertMoney("25000", mapped.ruleSet().subLimits().get("cataract"));
        assertEquals(Long.valueOf(57), mapped.ruleSet().sourceClauseIds().get("SUBLIMIT:cataract"));
        assertTrue(mapped.treatmentMatched());
        assertTrue(mapped.notes().stream().anyMatch(n -> n.contains("subject to a condition")));

        MappedRules small = RuleMapper.map(rules, new BigDecimal("100000"), "cataract", false);
        assertMoney("15000", small.ruleSet().subLimits().get("cataract"));
    }

    @Test
    void categoryLimitsAreNotTreatedAsTreatmentLimits() {
        MappedRules mapped = RuleMapper.map(List.of(
                rule("SUBLIMIT", "room, board & nursing expenses including icu", "25", "PERCENT_OF_SUM_INSURED", "OTHER", 53L)),
                SI, "icu", false);
        assertTrue(mapped.ruleSet().subLimits().isEmpty());
        assertFalse(mapped.treatmentMatched());
        assertTrue(mapped.notes().stream().anyMatch(n -> n.contains("category limit")));
    }

    @Test
    void coPayConditionDecidesWhereItIsStored() {
        MappedRules mapped = RuleMapper.map(
                List.of(rule("COPAY", null, "10", "PERCENT", "NON_NETWORK_HOSPITAL", 69L)),
                SI, "knee replacement", false);
        assertMoney("0", mapped.ruleSet().coPayPercent());
        assertMoney("10", mapped.ruleSet().coPayNonNetworkPercent());
        assertEquals(Long.valueOf(69), mapped.ruleSet().sourceClauseIds().get("COPAY:NON_NETWORK"));
    }

    @Test
    void coPayWithAnUncheckableConditionIsNotAppliedButExplained() {
        MappedRules mapped = RuleMapper.map(
                List.of(rule("COPAY", null, "20", "PERCENT", "OTHER", 132L)),
                SI, "knee replacement", false);
        assertMoney("0", mapped.ruleSet().coPayPercent());
        assertMoney("0", mapped.ruleSet().coPayNonNetworkPercent());
        assertTrue(mapped.notes().stream().anyMatch(n -> n.contains("co-pay")));
    }

    @Test
    void specificWaitingIsMatchedByTreatmentAlias() {
        List<RuleData> rules = List.of(
                rule("SPECIFIC_WAITING", "diabetes and related complications", "24", "MONTHS", "ALWAYS", 77L));

        MappedRules diabetes = RuleMapper.map(rules, SI, "diabetes", false);
        assertEquals(Integer.valueOf(24), diabetes.ruleSet().specificWaitingMonths().get("diabetes"));
        assertTrue(diabetes.treatmentMatched());

        MappedRules knee = RuleMapper.map(rules, SI, "knee replacement", false);
        assertTrue(knee.ruleSet().specificWaitingMonths().isEmpty());
        assertFalse(knee.treatmentMatched());
    }

    @Test
    void exclusionWithExceptionIsSkippedForAccidentsOnly() {
        List<RuleData> rules = List.of(
                rule("EXCLUSION", "dental treatment or surgery", null, "NONE", "ALWAYS", 88L, true));

        MappedRules illness = RuleMapper.map(rules, SI, "dental", false);
        assertTrue(illness.ruleSet().exclusions().contains("dental"));
        assertEquals(Long.valueOf(88), illness.ruleSet().sourceClauseIds().get("EXCLUSION:dental"));
        assertTrue(illness.notes().stream().anyMatch(n -> n.contains("exception")));

        MappedRules accident = RuleMapper.map(rules, SI, "dental", true);
        assertTrue(accident.ruleSet().exclusions().isEmpty());
        assertTrue(accident.notes().stream().anyMatch(n -> n.contains("exception")));
    }

    @Test
    void waitingPeriodsAreMappedFromRules() {
        MappedRules mapped = RuleMapper.map(List.of(
                rule("INITIAL_WAITING", null, "30", "DAYS", "ALWAYS", 75L),
                rule("PRE_EXISTING_WAITING", "pre existing diseases", "48", "MONTHS", "ALWAYS", 72L)),
                SI, "knee replacement", false);
        assertEquals(30, mapped.ruleSet().initialWaitingDays());
        assertEquals(Integer.valueOf(48), mapped.ruleSet().preExistingWaitingMonths());
        assertEquals(Long.valueOf(72), mapped.ruleSet().sourceClauseIds().get("PRE_EXISTING_WAITING"));
    }
}