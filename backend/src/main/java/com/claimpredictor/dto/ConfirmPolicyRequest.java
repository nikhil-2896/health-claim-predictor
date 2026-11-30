package com.claimpredictor.dto;

import java.math.BigDecimal;
import java.time.LocalDate;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Positive;

public record ConfirmPolicyRequest(
        @NotNull LocalDate startDate,
        LocalDate continuousCoverSince,
        @NotNull @Positive BigDecimal sumInsured) {
}