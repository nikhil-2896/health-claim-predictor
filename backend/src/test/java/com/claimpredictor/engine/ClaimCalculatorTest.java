package com.claimpredictor.engine;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.Map;
import java.util.Set;

import org.junit.jupiter.api.Test;

class ClaimCalculatorTest {

    private final ClaimCalculator calculator = new ClaimCalculator();

    private static BigDecimal bd(String v) {
        return new BigDecimal(v);
    }

    private static void assertMoney(String expected, BigDecimal actual) {
        assertEquals(0, bd(expected).compareTo(actual), "expected " + expected + " but was " + actual);
    }

    private static ClaimInput input(String procedure, int days, String rent, String proportional, String other) {
        return new ClaimInput(procedure, false,
                LocalDate.of(2025, 1, 1), LocalDate.of(2026, 6, 1),
                days, bd(rent), bd(proportional), bd(other), BigDecimal.ZERO);
    }

    @Test
    void proportionalDeductionAndCopay() {
        RuleSet rules = new RuleSet(bd("500000"), null, bd("3000"), bd("10"), 30,
                Map.of(), Map.of(), Set.of(),
                Map.of("ROOM_RENT_CAP", 12L, "COPAY", 15L));

        // room 5000 x 3 days = 15000, proportional 60000, other 20000 -> billed 95000
        ClaimResult result = calculator.calculate(rules, input("knee replacement", 3, "5000", "60000", "20000"));

        assertFalse(result.rejected());
        assertMoney("95000", result.billedTotal());
        // room 9000 + proportional 36000 + other 20000 = 65000, minus 10% co-pay = 58500
        assertMoney("58500", result.insurerPays());
        assertMoney("36500", result.userPays());
        assertTrue(result.breakdown().stream()
                .anyMatch(l -> l.step().equals("PROPORTIONAL_DEDUCTION") && Long.valueOf(12).equals(l.sourceClauseId())));
    }

    @Test
    void rejectedDuringSpecificWaitingPeriod() {
        RuleSet rules = new RuleSet(bd("500000"), null, null, null, 30,
                Map.of("cataract", 24), Map.of(), Set.of(), Map.of("WAITING:cataract", 21L));

        ClaimResult result = calculator.calculate(rules, input("Cataract", 1, "2000", "30000", "10000"));

        assertTrue(result.rejected());
        assertMoney("0", result.insurerPays());
        assertMoney("42000", result.userPays());
    }

    @Test
    void accidentSkipsWaitingPeriod() {
        RuleSet rules = new RuleSet(bd("500000"), null, null, null, 30,
                Map.of("cataract", 24), Map.of(), Set.of(), Map.of());
        ClaimInput accident = new ClaimInput("cataract", true,
                LocalDate.of(2025, 1, 1), LocalDate.of(2026, 6, 1),
                1, bd("2000"), bd("30000"), bd("10000"), BigDecimal.ZERO);

        ClaimResult result = calculator.calculate(rules, accident);

        assertFalse(result.rejected());
        assertMoney("42000", result.insurerPays());
    }

    @Test
    void subLimitCapsPayout() {
        RuleSet rules = new RuleSet(bd("500000"), null, null, null, 30,
                Map.of(), Map.of("cataract", bd("40000")), Set.of(), Map.of("SUBLIMIT:cataract", 30L));

        // room 2000 x 2 = 4000, proportional 30000, other 26000 -> billed 60000
        ClaimResult result = calculator.calculate(rules, input("cataract", 2, "2000", "30000", "26000"));

        assertMoney("40000", result.insurerPays());
        assertMoney("20000", result.userPays());
    }

    @Test
    void excludedTreatmentIsRejected() {
        RuleSet rules = new RuleSet(bd("500000"), null, null, null, 30,
                Map.of(), Map.of(), Set.of("cosmetic surgery"), Map.of());

        ClaimResult result = calculator.calculate(rules, input("Cosmetic Surgery", 1, "2000", "50000", "5000"));

        assertTrue(result.rejected());
        assertMoney("0", result.insurerPays());
    }
}