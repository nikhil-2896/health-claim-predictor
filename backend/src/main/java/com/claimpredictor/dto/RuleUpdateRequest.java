package com.claimpredictor.dto;

import java.math.BigDecimal;

import com.claimpredictor.entity.RuleCondition;
import com.claimpredictor.entity.RuleUnit;

import jakarta.validation.constraints.PositiveOrZero;
import jakarta.validation.constraints.Size;

/** Partial update: only the fields that are present are applied. */
public record RuleUpdateRequest(
        Boolean confirmed,
        Boolean rejected,
        @PositiveOrZero BigDecimal value,
        RuleUnit unit,
        RuleCondition condition,
        @Size(max = 500) String key) {

    public boolean hasNoChanges() {
        return confirmed == null && rejected == null && value == null
                && unit == null && condition == null && key == null;
    }
}