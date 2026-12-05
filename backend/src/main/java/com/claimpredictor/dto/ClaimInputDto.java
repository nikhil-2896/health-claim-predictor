package com.claimpredictor.dto;

import java.math.BigDecimal;
import java.time.LocalDate;

import com.claimpredictor.engine.ClaimInput;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.PositiveOrZero;
import jakarta.validation.constraints.Size;

public record ClaimInputDto(
        @NotBlank @Size(max = 200) String procedure,
        Boolean accident,
        @NotNull LocalDate policyStartDate,
        @NotNull LocalDate admissionDate,
        @NotNull @PositiveOrZero @Max(3650) Integer daysInHospital,
        @PositiveOrZero BigDecimal roomRentPerDay,
        @PositiveOrZero BigDecimal proportionalExpenses,
        @PositiveOrZero BigDecimal otherExpenses,
        @PositiveOrZero BigDecimal nonPayableAmount) {

    public ClaimInput toEngine() {
        return new ClaimInput(procedure, Boolean.TRUE.equals(accident), policyStartDate, admissionDate,
                daysInHospital, roomRentPerDay, proportionalExpenses, otherExpenses, nonPayableAmount);
    }
}
