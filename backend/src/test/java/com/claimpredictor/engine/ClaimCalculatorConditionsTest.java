package com.claimpredictor.engine;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.Map;
import java.util.Set;

import org.junit.jupiter.api.Test;

class ClaimCalculatorConditionsTest {

    private static final LocalDate START = LocalDate.of(2025, 1, 1);
    private static final LocalDate JUNE_2026 = LocalDate.of(2026, 6, 1);

    private final ClaimCalculator calculator = new ClaimCalculator();

    private static BigDecimal bd(String v) {
        return new BigDecimal(v);
    }

    private static void assertMoney(String expected, BigDecimal actual) {
        assertEquals(0, bd(expected).compareTo(actual), "expected " + expected + " but was " + actual);
    }

    private static RuleSet rules(BigDecimal cap, boolean proportionate, BigDecimal always, BigDecimal network,
                                 BigDecimal nonNetwork, Integer preExistingMonths, Map<String, Long> clauses) {
        return new RuleSet(bd("500000"), null, cap, proportionate, always, network, nonNetwork, 30,
                preExistingMonths, Map.of(), Map.of(), Set.of(), clauses);
    }

    private static ClaimInput input(Boolean network, boolean preExisting, LocalDate admission, int days,
                                    String rent, String proportional, String other) {
        return new ClaimInput("knee replacement", false, network, preExisting, START, admission, days,
                bd(rent), bd(proportional), bd(other), BigDecimal.ZERO);
    }

    @Test
    void nonNetworkCoPayAppliesOnlyAtNonNetworkHospitals() {
        RuleSet rules = rules(null, false, null, null, bd("10"), null, Map.of("COPAY:NON_NETWORK", 5L));

        ClaimResult nonNetwork = calculator.calculate(rules, input(false, false, JUNE_2026, 1, "2000", "30000", "8000"));
        assertMoney("36000", nonNetwork.insurerPays());
        assertTrue(nonNetwork.breakdown().stream()
                .anyMatch(l -> l.step().equals("COPAY") && Long.valueOf(5).equals(l.sourceClauseId())));

        ClaimResult network = calculator.calculate(rules, input(true, false, JUNE_2026, 1, "2000", "30000", "8000"));
        assertMoney("40000", network.insurerPays());
        assertTrue(network.breakdown().stream().noneMatch(l -> l.step().equals("COPAY")));
    }

    @Test
    void unknownNetworkStatusDoesNotApplyConditionalCoPay() {
        RuleSet rules = rules(null, false, null, null, bd("10"), null, Map.of());
        ClaimResult result = calculator.calculate(rules, input(null, false, JUNE_2026, 1, "2000", "30000", "8000"));
        assertMoney("40000", result.insurerPays());
    }

    @Test
    void coPayIsCappedAtOneHundredPercent() {
        RuleSet rules = rules(null, false, bd("80"), null, bd("40"), null, Map.of());
        ClaimResult result = calculator.calculate(rules, input(false, false, JUNE_2026, 1, "2000", "30000", "8000"));
        assertFalse(result.rejected());
        assertMoney("0", result.insurerPays());
    }

    @Test
    void preExistingConditionIsRejectedDuringItsWaitingPeriodOnly() {
        RuleSet rules = rules(null, false, null, null, null, 48, Map.of("PRE_EXISTING_WAITING", 9L));

        ClaimResult early = calculator.calculate(rules, input(true, true, JUNE_2026, 1, "2000", "30000", "8000"));
        assertTrue(early.rejected());
        assertEquals(Long.valueOf(9), early.breakdown().get(early.breakdown().size() - 1).sourceClauseId());

        ClaimResult notPreExisting = calculator.calculate(rules, input(true, false, JUNE_2026, 1, "2000", "30000", "8000"));
        assertFalse(notPreExisting.rejected());

        // START + 48 months = 2029-01-01, so 2029-02-01 is after the waiting period
        ClaimResult late = calculator.calculate(rules,
                input(true, true, LocalDate.of(2029, 2, 1), 1, "2000", "30000", "8000"));
        assertFalse(late.rejected());
    }

    @Test
    void roomCapWithoutProportionateDeductionOnlyCutsTheRoom() {
        RuleSet rules = rules(bd("3000"), false, null, null, null, null, Map.of("ROOM_RENT_CAP", 12L));

        ClaimResult result = calculator.calculate(rules, input(true, false, JUNE_2026, 3, "5000", "60000", "20000"));

        // billed 95000, room cut (5000 - 3000) x 3 = 6000, nothing else reduced
        assertMoney("89000", result.insurerPays());
        assertTrue(result.breakdown().stream().anyMatch(l -> l.step().equals("ROOM_RENT_CAP")));
        assertTrue(result.breakdown().stream().noneMatch(l -> l.step().equals("PROPORTIONAL_DEDUCTION")));
    }
}