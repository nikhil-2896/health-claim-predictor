package com.claimpredictor.controller;

import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.claimpredictor.dto.CalculateRequest;
import com.claimpredictor.engine.ClaimResult;
import com.claimpredictor.service.CalculationService;

import jakarta.validation.Valid;

@RestController
@RequestMapping("/api")
public class CalculatorController {

    private final CalculationService calculationService;

    public CalculatorController(CalculationService calculationService) {
        this.calculationService = calculationService;
    }

    @PostMapping("/calculate")
    public ClaimResult calculate(@Valid @RequestBody CalculateRequest request) {
        return calculationService.calculate(request);
    }
}