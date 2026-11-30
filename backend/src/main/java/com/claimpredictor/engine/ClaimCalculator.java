package com.claimpredictor.engine;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.List;

import org.springframework.stereotype.Component;

/**
 * Deterministic payout calculation. No AI, no database: pure input -> output,
 * so it is easy to unit test and every number can be explained.
 *
 * Order of steps (policy-specific in real life, fixed here by design):
 * exclusion -> waiting periods -> non-payable items -> room-rent cap (and proportional
 * deduction when the policy has it) -> sub-limit -> co-pay -> sum-insured cap.
 */
@Component
public class ClaimCalculator {

    private static final BigDecimal HUNDRED = BigDecimal.valueOf(100);

    public ClaimResult calculate(RuleSet rules, ClaimInput in) {
        Tracker t = new Tracker();
        String procedure = in.procedure() == null ? "" : in.procedure().trim().toLowerCase();

        BigDecimal days = BigDecimal.valueOf(in.daysInHospital());
        BigDecimal roomTotal = in.roomRentPerDay().multiply(days);
        BigDecimal billed = roomTotal.add(in.proportionalExpenses()).add(in.otherExpenses());
        t.add("BILLED", billed, "Total hospital bill as entered", null);

        // 1. Exclusion
        if (rules.exclusions().contains(procedure)) {
            return reject(t, billed,
                    "'" + procedure + "' is excluded under this policy",
                    rules.sourceClauseIds().get("EXCLUSION:" + procedure));
        }

        // 2. Waiting periods (accidents skip them)
        if (!in.accident()) {
            long daysSinceStart = ChronoUnit.DAYS.between(in.policyStartDate(), in.admissionDate());
            if (daysSinceStart < rules.initialWaitingDays()) {
                return reject(t, billed,
                        "Admission is within the initial waiting period of "
                                + rules.initialWaitingDays() + " days",
                        rules.sourceClauseIds().get("INITIAL_WAITING"));
            }
            if (in.preExistingCondition() && rules.preExistingWaitingMonths() != null
                    && in.admissionDate().isBefore(in.policyStartDate().plusMonths(rules.preExistingWaitingMonths()))) {
                return reject(t, billed,
                        "Pre-existing conditions are not covered during the first "
                                + rules.preExistingWaitingMonths() + " months of continuous cover",
                        rules.sourceClauseIds().get("PRE_EXISTING_WAITING"));
            }
            Integer months = rules.specificWaitingMonths().get(procedure);
            if (months != null
                    && in.admissionDate().isBefore(in.policyStartDate().plusMonths(months))) {
                return reject(t, billed,
                        "'" + procedure + "' has a waiting period of " + months + " months",
                        rules.sourceClauseIds().get("WAITING:" + procedure));
            }
        }

        // 3. Non-payable items
        BigDecimal other = in.otherExpenses().subtract(in.nonPayableAmount()).max(BigDecimal.ZERO);
        BigDecimal nonPayable = in.otherExpenses().subtract(other);
        if (nonPayable.signum() > 0) {
            t.add("NON_PAYABLE", nonPayable.negate(),
                    "Consumables and non-payable items are not covered", null);
        }

        // 4. Room-rent cap, and proportional deduction when the policy has it
        BigDecimal cap = rules.roomRentCapPerDay();
        if (cap != null && in.roomRentPerDay().compareTo(cap) > 0) {
            Long clause = rules.sourceClauseIds().get("ROOM_RENT_CAP");
            BigDecimal roomPayable = cap.multiply(days);
            BigDecimal roomCut = roomTotal.subtract(roomPayable);
            t.add("ROOM_RENT_CAP", roomCut.negate(),
                    "Room rent " + in.roomRentPerDay() + "/day is above the cap of " + cap + "/day",
                    clause);

            if (rules.proportionateDeduction()) {
                BigDecimal factor = cap.divide(in.roomRentPerDay(), 6, RoundingMode.HALF_UP);
                BigDecimal proportionalPayable = in.proportionalExpenses()
                        .multiply(factor).setScale(2, RoundingMode.HALF_UP);
                BigDecimal proportionalCut = in.proportionalExpenses().subtract(proportionalPayable);
                t.add("PROPORTIONAL_DEDUCTION", proportionalCut.negate(),
                        "Doctor, OT and nursing charges reduced to "
                                + factor.multiply(HUNDRED).setScale(0, RoundingMode.HALF_UP)
                                + "% because room rent exceeded the cap",
                        clause);
            }
        }

        // 5. Sub-limit for this procedure
        BigDecimal subLimit = rules.subLimits().get(procedure);
        if (subLimit != null && t.running.compareTo(subLimit) > 0) {
            t.add("SUBLIMIT", subLimit.subtract(t.running),
                    "Payout for '" + procedure + "' is limited to " + subLimit,
                    rules.sourceClauseIds().get("SUBLIMIT:" + procedure));
        }

        // 6. Co-pay (always, plus the one that depends on network / non-network hospital)
        BigDecimal coPay = rules.coPayPercent();
        String coPayKey = "COPAY";
        String where = "";
        if (Boolean.TRUE.equals(in.networkHospital()) && rules.coPayNetworkPercent().signum() > 0) {
            coPay = coPay.add(rules.coPayNetworkPercent());
            if (rules.coPayPercent().signum() == 0) {
                coPayKey = "COPAY:NETWORK";
            }
            where = " at a network hospital";
        } else if (Boolean.FALSE.equals(in.networkHospital()) && rules.coPayNonNetworkPercent().signum() > 0) {
            coPay = coPay.add(rules.coPayNonNetworkPercent());
            if (rules.coPayPercent().signum() == 0) {
                coPayKey = "COPAY:NON_NETWORK";
            }
            where = " at a non-network hospital";
        }
        coPay = coPay.min(HUNDRED);
        if (coPay.signum() > 0) {
            BigDecimal share = t.running.multiply(coPay).divide(HUNDRED, 2, RoundingMode.HALF_UP);
            t.add("COPAY", share.negate(),
                    "You pay " + coPay.stripTrailingZeros().toPlainString()
                            + "% of the admissible amount" + where + " (co-pay)",
                    rules.sourceClauseIds().get(coPayKey));
        }

        // 7. Sum-insured cap
        BigDecimal available = rules.remainingSumInsured() != null
                ? rules.remainingSumInsured()
                : rules.sumInsured();
        if (available != null && t.running.compareTo(available) > 0) {
            t.add("SUM_INSURED_CAP", available.subtract(t.running),
                    "Payout cannot exceed the available sum insured of " + available,
                    rules.sourceClauseIds().get("SUM_INSURED"));
        }

        BigDecimal insurerPays = t.running.setScale(2, RoundingMode.HALF_UP);
        BigDecimal userPays = billed.subtract(insurerPays).setScale(2, RoundingMode.HALF_UP);
        return new ClaimResult(billed, insurerPays, userPays, false, t.lines);
    }

    private ClaimResult reject(Tracker t, BigDecimal billed, String reason, Long clauseId) {
        t.add("REJECTED", t.running.negate(), reason, clauseId);
        return new ClaimResult(billed, BigDecimal.ZERO.setScale(2), billed.setScale(2, RoundingMode.HALF_UP),
                true, t.lines);
    }

    /** Collects each step and keeps the running admissible amount. */
    private static final class Tracker {
        final List<BreakdownLine> lines = new ArrayList<>();
        BigDecimal running = BigDecimal.ZERO;

        void add(String step, BigDecimal change, String reason, Long clauseId) {
            running = running.add(change);
            lines.add(new BreakdownLine(step, change, running, reason, clauseId));
        }
    }
}