package com.claimpredictor.controller;

import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.claimpredictor.dto.ConfirmPolicyRequest;
import com.claimpredictor.dto.PolicyResponse;
import com.claimpredictor.dto.RuleResponse;
import com.claimpredictor.dto.RuleUpdateRequest;
import com.claimpredictor.security.AuthUser;
import com.claimpredictor.service.ReviewService;

import jakarta.validation.Valid;

@RestController
@RequestMapping("/api/policies/{id}")
public class ReviewController {

    private final ReviewService reviewService;

    public ReviewController(ReviewService reviewService) {
        this.reviewService = reviewService;
    }

    @PatchMapping("/rules/{ruleId}")
    public RuleResponse updateRule(@AuthenticationPrincipal AuthUser user, @PathVariable Long id,
                                   @PathVariable Long ruleId, @Valid @RequestBody RuleUpdateRequest request) {
        return reviewService.updateRule(user.id(), id, ruleId, request);
    }

    @PostMapping("/confirm")
    public PolicyResponse confirm(@AuthenticationPrincipal AuthUser user, @PathVariable Long id,
                                  @Valid @RequestBody ConfirmPolicyRequest request) {
        return reviewService.confirm(user.id(), id, request);
    }
}