package com.claimpredictor.controller;

import java.util.List;

import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import com.claimpredictor.dto.PolicyResponse;
import com.claimpredictor.dto.RuleResponse;
import com.claimpredictor.security.AuthUser;
import com.claimpredictor.service.PolicyAnalysisService;

@RestController
@RequestMapping("/api/policies/{id}")
public class AnalysisController {

    private final PolicyAnalysisService analysisService;

    public AnalysisController(PolicyAnalysisService analysisService) {
        this.analysisService = analysisService;
    }

    @PostMapping("/analyze")
    @ResponseStatus(HttpStatus.ACCEPTED)
    public PolicyResponse analyze(@AuthenticationPrincipal AuthUser user, @PathVariable Long id) {
        return analysisService.start(user.id(), id);
    }

    @GetMapping("/rules")
    public List<RuleResponse> rules(@AuthenticationPrincipal AuthUser user, @PathVariable Long id) {
        return analysisService.rules(user.id(), id);
    }
}