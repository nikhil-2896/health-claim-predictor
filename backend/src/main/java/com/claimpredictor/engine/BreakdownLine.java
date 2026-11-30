package com.claimpredictor.engine;

import java.math.BigDecimal;

/** One step of the calculation, shown to the user as "why". */
public record BreakdownLine(
        String step,
        BigDecimal amountChange,
        BigDecimal runningTotal,
        String reason,
        Long sourceClauseId) {
}