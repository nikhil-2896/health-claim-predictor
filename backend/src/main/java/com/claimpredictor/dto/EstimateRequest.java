package com.claimpredictor.dto;

import java.math.BigDecimal;
import java.time.LocalDate;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.PositiveOrZero;
import jakarta.validation.constraints.Size;

public record EstimateRequest(
        @NotBlank @Size(max = 200) String treatment,
        @NotNull LocalDate admissionDate,
        @NotNull @PositiveOrZero @Max(3650) Integer daysInHospital,
        @NotNull Boolean networkHospital,
        Boolean accident,
        Boolean preExistingCondition,
        @PositiveOrZero BigDecimal roomRentPerDay,
        @PositiveOrZero BigDecimal proportionalExpenses,
        @PositiveOrZero BigDecimal otherExpenses,
        @PositiveOrZero BigDecimal nonPayableAmount) {
}
