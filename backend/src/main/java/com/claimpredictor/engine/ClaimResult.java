package com.claimpredictor.engine;

import java.math.BigDecimal;
import java.util.List;

public record ClaimResult(
        BigDecimal billedTotal,
        BigDecimal insurerPays,
        BigDecimal userPays,
        boolean rejected,
        List<BreakdownLine> breakdown) {
}