package com.claimpredictor.mapping;

import java.math.BigDecimal;

/** A confirmed rule, reduced to what the mapper needs (no database types). */
public record RuleData(
        Long id,
        String ruleType,
        String key,
        BigDecimal value,
        String unit,
        String condition,
        String conditionText,
        Long sourceClauseId,
        boolean hasException) {
}