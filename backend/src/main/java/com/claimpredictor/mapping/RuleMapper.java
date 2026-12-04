package com.claimpredictor.mapping;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

import com.claimpredictor.engine.RuleSet;

/**
 * Turns a policy's confirmed rules into the RuleSet for ONE claim (one selected treatment).
 * Pure Java. Rules it cannot apply safely are reported as notes, never silently dropped:
 * a wrong rejection of a valid claim is the worst error this product can make.
 * A co-pay or an initial waiting period that names a specific cover or benefit, and a
 * pre-existing waiting period that names another cover, are never applied to every claim.
 */
public final class RuleMapper {

    private static final BigDecimal HUNDRED = BigDecimal.valueOf(100);

    private RuleMapper() {
    }

    public static MappedRules map(List<RuleData> rules, BigDecimal sumInsured, String treatment, boolean accident) {
        String alias = TreatmentAliases.normalize(treatment);

        Pick roomCap = new Pick();
        Pick coPay = new Pick();
        Pick coPayNetwork = new Pick();
        Pick coPayNonNetwork = new Pick();
        Pick initialDays = new Pick();
        Pick preExisting = new Pick();
        Pick waiting = new Pick();
        Pick limit = new Pick();
        Long exclusionClause = null;
        boolean excluded = false;
        boolean proportionate = false;
        boolean matched = false;
        List<String> notes = new ArrayList<>();

        for (RuleData r : rules) {
            String unit = r.unit() == null ? "" : r.unit();
            String condition = r.condition() == null ? "ALWAYS" : r.condition();
            switch (r.ruleType()) {
                case "ROOM_RENT_CAP" -> {
                    BigDecimal perDay = perDayAmount(r.value(), unit, sumInsured);
                    String key = TreatmentAliases.normalize(r.key());
                    if (perDay == null) {
                        notes.add("A room-rent limit could not be converted to an amount per day and was not applied.");
                    } else if (key.contains("icu") || key.contains("intensive")) {
                        notes.add("The policy also limits ICU charges to " + describe(r.value(), unit)
                                + ". ICU days are not modelled yet, so the room limit is applied to the whole stay.");
                    } else {
                        roomCap.offerMin(perDay, r.sourceClauseId());
                    }
                }
                case "COPAY" -> {
                    if (hasKey(r)) {
                        notes.add(coPayText(r) + " applies to '" + TreatmentAliases.normalize(r.key())
                                + "' only, not to every claim, so it was not applied.");
                    } else if (r.value() == null || !"PERCENT".equals(unit)) {
                        notes.add("A co-pay rule without a percentage was not applied.");
                    } else if ("ALWAYS".equals(condition)) {
                        coPay.offerMax(r.value(), r.sourceClauseId());
                    } else if ("NON_NETWORK_HOSPITAL".equals(condition)) {
                        coPayNonNetwork.offerMax(r.value(), r.sourceClauseId());
                    } else if ("NETWORK_HOSPITAL".equals(condition)) {
                        coPayNetwork.offerMax(r.value(), r.sourceClauseId());
                    } else {
                        notes.add("A co-pay of " + r.value().stripTrailingZeros().toPlainString()
                                + "% depends on a condition this tool cannot check automatically and was not applied"
                                + conditionSuffix(r) + ".");
                    }
                }
                case "INITIAL_WAITING" -> {
                    if (hasKey(r)) {
                        notes.add(waitingText(r, unit) + " applies to '" + TreatmentAliases.normalize(r.key())
                                + "' only, not to every claim, so it was not applied.");
                    } else if (r.value() != null && "DAYS".equals(unit)) {
                        initialDays.offerMax(r.value(), r.sourceClauseId());
                    } else {
                        notes.add("An initial waiting period could not be read as a number of days and was not applied.");
                    }
                }
                case "PRE_EXISTING_WAITING" -> {
                    if (namesAnotherCover(r)) {
                        notes.add(waitingText(r, unit) + " for pre-existing conditions applies to '"
                                + TreatmentAliases.normalize(r.key()) + "' only, not to every claim, so it was not applied.");
                    } else if (r.value() != null && "MONTHS".equals(unit)) {
                        preExisting.offerMax(r.value(), r.sourceClauseId());
                    } else {
                        notes.add("The pre-existing waiting period could not be read as a number of months and was not applied.");
                    }
                }
                case "SPECIFIC_WAITING" -> {
                    if (TreatmentAliases.of(r.key()).contains(alias)) {
                        matched = true;
                        if (r.value() == null || !"MONTHS".equals(unit)) {
                            notes.add("A waiting period for '" + alias + "' could not be read as a number of months and was not applied.");
                        } else if (!"ALWAYS".equals(condition)) {
                            notes.add("A waiting period of " + r.value().stripTrailingZeros().toPlainString()
                                    + " months for '" + alias + "' depends on a condition and was not applied"
                                    + conditionSuffix(r) + "; check the clause.");
                        } else {
                            waiting.offerMax(r.value(), r.sourceClauseId());
                        }
                    }
                }
                case "SUBLIMIT" -> {
                    if (r.key() != null && TreatmentAliases.isExpenseCategory(r.key())) {
                        notes.add("A limit of " + describe(r.value(), unit) + " applies to '"
                                + TreatmentAliases.normalize(r.key())
                                + "' in total. This is a category limit and is not applied automatically yet.");
                    } else if (TreatmentAliases.of(r.key()).contains(alias)) {
                        matched = true;
                        BigDecimal amount = limitAmount(r.value(), unit, sumInsured);
                        if (amount == null) {
                            notes.add("A limit for '" + alias + "' could not be converted to an amount and was not applied.");
                        } else {
                            limit.offerMin(amount, r.sourceClauseId());
                            if (!"ALWAYS".equals(condition)) {
                                notes.add("The limit for '" + alias + "' applies subject to a condition in the policy; see the clause.");
                            }
                        }
                    }
                }
                case "EXCLUSION" -> {
                    if (TreatmentAliases.of(r.key()).contains(alias)) {
                        matched = true;
                        if (!"ALWAYS".equals(condition)) {
                            notes.add("'" + alias + "' may be excluded depending on a condition in the policy and was not applied automatically; check the clause.");
                        } else if (r.hasException() && accident) {
                            notes.add("'" + alias + "' is excluded unless an exception applies. Because you said it was an accident, the exclusion was not applied; confirm the exception with the insurer.");
                        } else {
                            excluded = true;
                            exclusionClause = r.sourceClauseId();
                            if (r.hasException()) {
                                notes.add("'" + alias + "' is excluded unless an exception in the clause applies; this estimate assumes the exception does not apply.");
                            }
                        }
                    }
                }
                case "PROPORTIONATE_DEDUCTION" -> proportionate = true;
                default -> {
                }
            }
        }

        int initial = initialDays.value == null ? 0 : whole(initialDays.value);
        Integer preMonths = preExisting.value == null ? null : whole(preExisting.value);

        Map<String, Integer> waits = new HashMap<>();
        if (waiting.value != null) {
            waits.put(alias, whole(waiting.value));
        }
        Map<String, BigDecimal> limits = new HashMap<>();
        if (limit.value != null) {
            limits.put(alias, limit.value);
        }
        Set<String> exclusions = excluded ? Set.of(alias) : Set.of();

        Map<String, Long> clauses = new HashMap<>();
        putClause(clauses, "ROOM_RENT_CAP", roomCap.clause);
        putClause(clauses, "COPAY", coPay.clause);
        putClause(clauses, "COPAY:NETWORK", coPayNetwork.clause);
        putClause(clauses, "COPAY:NON_NETWORK", coPayNonNetwork.clause);
        putClause(clauses, "INITIAL_WAITING", initialDays.clause);
        putClause(clauses, "PRE_EXISTING_WAITING", preExisting.clause);
        putClause(clauses, "WAITING:" + alias, waiting.clause);
        putClause(clauses, "SUBLIMIT:" + alias, limit.clause);
        putClause(clauses, "EXCLUSION:" + alias, exclusionClause);

        RuleSet ruleSet = new RuleSet(sumInsured, null, roomCap.value, proportionate,
                coPay.valueOrZero(), coPayNetwork.valueOrZero(), coPayNonNetwork.valueOrZero(),
                initial, preMonths, waits, limits, exclusions, clauses);
        return new MappedRules(ruleSet, matched, notes);
    }

    private static boolean hasKey(RuleData r) {
        return r.key() != null && !r.key().isBlank();
    }

    /** A pre-existing waiting period whose key names something other than pre-existing diseases belongs to another cover. */
    private static boolean namesAnotherCover(RuleData r) {
        if (!hasKey(r)) {
            return false;
        }
        String key = TreatmentAliases.normalize(r.key());
        return !(key.contains("pre-exist") || key.contains("pre exist") || key.contains("preexist")
                || key.matches(".*\\bped\\b.*"));
    }

    private static String coPayText(RuleData r) {
        return r.value() == null
                ? "A co-pay"
                : "A co-pay of " + r.value().stripTrailingZeros().toPlainString() + "%";
    }

    private static String waitingText(RuleData r, String unit) {
        return r.value() == null ? "A waiting period" : "A waiting period of " + describe(r.value(), unit);
    }

    private static int whole(BigDecimal value) {
        return value.setScale(0, RoundingMode.CEILING).intValue();
    }

    private static void putClause(Map<String, Long> clauses, String key, Long clause) {
        if (clause != null) {
            clauses.put(key, clause);
        }
    }

    private static BigDecimal percentOf(BigDecimal sumInsured, BigDecimal percent) {
        return sumInsured.multiply(percent).divide(HUNDRED, 2, RoundingMode.HALF_UP);
    }

    private static BigDecimal perDayAmount(BigDecimal value, String unit, BigDecimal sumInsured) {
        if (value == null) {
            return null;
        }
        return switch (unit) {
            case "INR_PER_DAY" -> value;
            case "PERCENT_OF_SUM_INSURED_PER_DAY" -> percentOf(sumInsured, value);
            default -> null;
        };
    }

    private static BigDecimal limitAmount(BigDecimal value, String unit, BigDecimal sumInsured) {
        if (value == null) {
            return null;
        }
        return switch (unit) {
            case "INR" -> value;
            case "PERCENT_OF_SUM_INSURED" -> percentOf(sumInsured, value);
            default -> null;
        };
    }

    private static String describe(BigDecimal value, String unit) {
        if (value == null) {
            return "an amount that is not stated";
        }
        String number = value.stripTrailingZeros().toPlainString();
        return switch (unit) {
            case "INR" -> "INR " + number;
            case "INR_PER_DAY" -> "INR " + number + " per day";
            case "PERCENT_OF_SUM_INSURED" -> number + "% of the sum insured";
            case "PERCENT_OF_SUM_INSURED_PER_DAY" -> number + "% of the sum insured per day";
            case "DAYS" -> number + " days";
            case "MONTHS" -> number + " months";
            default -> number;
        };
    }

    private static String conditionSuffix(RuleData r) {
        String text = r.conditionText();
        return text == null || text.isBlank() ? "" : " (" + text.trim() + ")";
    }

    /** Keeps the best value seen so far and the clause it came from. */
    private static final class Pick {
        BigDecimal value;
        Long clause;

        void offerMax(BigDecimal candidate, Long candidateClause) {
            if (value == null || candidate.compareTo(value) > 0) {
                value = candidate;
                clause = candidateClause;
            }
        }

        void offerMin(BigDecimal candidate, Long candidateClause) {
            if (value == null || candidate.compareTo(value) < 0) {
                value = candidate;
                clause = candidateClause;
            }
        }

        BigDecimal valueOrZero() {
            return value == null ? BigDecimal.ZERO : value;
        }
    }
}