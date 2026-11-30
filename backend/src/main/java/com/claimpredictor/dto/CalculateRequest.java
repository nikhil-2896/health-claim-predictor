package com.claimpredictor.dto;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;

public record CalculateRequest(
        @NotNull @Valid RuleSetDto rules,
        @NotNull @Valid ClaimInputDto input) {
}