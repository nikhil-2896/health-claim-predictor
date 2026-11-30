package com.claimpredictor.engine;

import java.math.BigDecimal;
import java.util.HashMap;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

/**
 * The structured rules that apply to one claim.
 * sourceClauseIds maps a rule name ("ROOM_RENT_CAP", "COPAY", "COPAY:NON_NETWORK",
 * "SUBLIMIT:cataract", ...) to the policy clause it came from, so every deduction can cite its source.
 */
public record RuleSet(
        BigDecimal sumInsured,
        BigDecimal remainingSumInsured,
        BigDecimal roomRentCapPerDay,
        boolean proportionateDeduction,
        BigDecimal coPayPercent,            // always applies
        BigDecimal coPayNetworkPercent,     // applies at network hospitals
        BigDecimal coPayNonNetworkPercent,  // applies at non-network hospitals
        int initialWaitingDays,
        Integer preExistingWaitingMonths,
        Map<String, Integer> specificWaitingMonths,
        Map<String, BigDecimal> subLimits,
        Set<String> exclusions,
        Map<String, Long> sourceClauseIds) {

    public RuleSet {
        coPayPercent = zeroIfNull(coPayPercent);
        coPayNetworkPercent = zeroIfNull(coPayNetworkPercent);
        coPayNonNetworkPercent = zeroIfNull(coPayNonNetworkPercent);
        specificWaitingMonths = lowerKeys(specificWaitingMonths);
        subLimits = lowerKeys(subLimits);
        exclusions = exclusions == null
                ? Set.of()
                : exclusions.stream().map(s -> s.trim().toLowerCase()).collect(Collectors.toSet());
        sourceClauseIds = sourceClauseIds == null ? Map.of() : sourceClauseIds;
    }

    /** Legacy form used by the stateless /api/calculate endpoint: proportional deduction on, co-pay always. */
    public RuleSet(BigDecimal sumInsured, BigDecimal remainingSumInsured, BigDecimal roomRentCapPerDay,
                   BigDecimal coPayPercent, int initialWaitingDays, Map<String, Integer> specificWaitingMonths,
                   Map<String, BigDecimal> subLimits, Set<String> exclusions, Map<String, Long> sourceClauseIds) {
        this(sumInsured, remainingSumInsured, roomRentCapPerDay, true, coPayPercent, null, null,
                initialWaitingDays, null, specificWaitingMonths, subLimits, exclusions, sourceClauseIds);
    }

    private static BigDecimal zeroIfNull(BigDecimal value) {
        return value == null ? BigDecimal.ZERO : value;
    }

    private static <V> Map<String, V> lowerKeys(Map<String, V> input) {
        Map<String, V> out = new HashMap<>();
        if (input != null) {
            input.forEach((k, v) -> out.put(k.trim().toLowerCase(), v));
        }
        return out;
    }
}