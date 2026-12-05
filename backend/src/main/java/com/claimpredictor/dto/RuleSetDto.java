package com.claimpredictor.dto;

import java.math.BigDecimal;
import java.util.Map;
import java.util.Set;

import com.claimpredictor.engine.RuleSet;

import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.PositiveOrZero;

public record RuleSetDto(
        @NotNull @PositiveOrZero BigDecimal sumInsured,
        @PositiveOrZero BigDecimal remainingSumInsured,
        @PositiveOrZero BigDecimal roomRentCapPerDay,
        @DecimalMin("0") @DecimalMax("100") BigDecimal coPayPercent,
        @PositiveOrZero Integer initialWaitingDays,
        Map<String, @NotNull @PositiveOrZero Integer> specificWaitingMonths,
        Map<String, @NotNull @PositiveOrZero BigDecimal> subLimits,
        Set<String> exclusions,
        Map<String, Long> sourceClauseIds) {

    public RuleSet toEngine() {
        return new RuleSet(sumInsured, remainingSumInsured, roomRentCapPerDay, coPayPercent,
                initialWaitingDays == null ? 0 : initialWaitingDays,
                specificWaitingMonths, subLimits, exclusions, sourceClauseIds);
    }
}
