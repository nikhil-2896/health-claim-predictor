package com.claimpredictor.dto;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;

import com.claimpredictor.engine.BreakdownLine;

public record EstimateResponse(
        BigDecimal billedTotal,
        BigDecimal insurerPays,
        BigDecimal userPays,
        boolean rejected,
        boolean treatmentMatched,
        List<BreakdownLine> breakdown,
        Map<Long, RuleResponse.SourceClause> sources,
        List<String> notes) {
}