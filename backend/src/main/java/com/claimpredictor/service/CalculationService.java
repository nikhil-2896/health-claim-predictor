package com.claimpredictor.service;

import org.springframework.stereotype.Service;

import com.claimpredictor.dto.CalculateRequest;
import com.claimpredictor.dto.ClaimInputDto;
import com.claimpredictor.engine.ClaimCalculator;
import com.claimpredictor.engine.ClaimResult;
import com.claimpredictor.exception.BadRequestException;

@Service
public class CalculationService {

    private final ClaimCalculator calculator;

    public CalculationService(ClaimCalculator calculator) {
        this.calculator = calculator;
    }

    public ClaimResult calculate(CalculateRequest request) {
        ClaimInputDto input = request.input();
        if (input.admissionDate().isBefore(input.policyStartDate())) {
            throw new BadRequestException("admissionDate cannot be before policyStartDate");
        }
        return calculator.calculate(request.rules().toEngine(), input.toEngine());
    }
}