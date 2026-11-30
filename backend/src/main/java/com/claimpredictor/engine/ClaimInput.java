package com.claimpredictor.engine;

import java.math.BigDecimal;
import java.time.LocalDate;

/**
 * What the user enters before a hospital admission.
 * policyStartDate = the date waiting periods count from (start of continuous cover)
 * networkHospital = true/false, or null when unknown (conditional co-pay is then not applied)
 * proportionalExpenses = charges that shrink with the room-rent cap when the policy says so
 * otherExpenses = pharmacy, diagnostics, etc.
 * nonPayableAmount = consumables the insurer never pays, taken out of otherExpenses
 */
public record ClaimInput(
        String procedure,
        boolean accident,
        Boolean networkHospital,
        boolean preExistingCondition,
        LocalDate policyStartDate,
        LocalDate admissionDate,
        int daysInHospital,
        BigDecimal roomRentPerDay,
        BigDecimal proportionalExpenses,
        BigDecimal otherExpenses,
        BigDecimal nonPayableAmount) {

    public ClaimInput {
        roomRentPerDay = roomRentPerDay == null ? BigDecimal.ZERO : roomRentPerDay;
        proportionalExpenses = proportionalExpenses == null ? BigDecimal.ZERO : proportionalExpenses;
        otherExpenses = otherExpenses == null ? BigDecimal.ZERO : otherExpenses;
        nonPayableAmount = nonPayableAmount == null ? BigDecimal.ZERO : nonPayableAmount;
    }

    /** Legacy form used by the stateless /api/calculate endpoint. */
    public ClaimInput(String procedure, boolean accident, LocalDate policyStartDate, LocalDate admissionDate,
                      int daysInHospital, BigDecimal roomRentPerDay, BigDecimal proportionalExpenses,
                      BigDecimal otherExpenses, BigDecimal nonPayableAmount) {
        this(procedure, accident, null, false, policyStartDate, admissionDate, daysInHospital,
                roomRentPerDay, proportionalExpenses, otherExpenses, nonPayableAmount);
    }
}