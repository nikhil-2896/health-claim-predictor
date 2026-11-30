package com.claimpredictor.controller;

import java.util.List;

import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.claimpredictor.dto.EstimateRequest;
import com.claimpredictor.dto.EstimateResponse;
import com.claimpredictor.dto.TreatmentOption;
import com.claimpredictor.security.AuthUser;
import com.claimpredictor.service.EstimateService;

import jakarta.validation.Valid;

@RestController
@RequestMapping("/api/policies/{id}")
public class EstimateController {

    private final EstimateService estimateService;

    public EstimateController(EstimateService estimateService) {
        this.estimateService = estimateService;
    }

    @GetMapping("/treatments")
    public List<TreatmentOption> treatments(@AuthenticationPrincipal AuthUser user, @PathVariable Long id) {
        return estimateService.treatments(user.id(), id);
    }

    @PostMapping("/estimate")
    public EstimateResponse estimate(@AuthenticationPrincipal AuthUser user, @PathVariable Long id,
                                     @Valid @RequestBody EstimateRequest request) {
        return estimateService.estimate(user.id(), id, request);
    }
}