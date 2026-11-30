package com.claimpredictor.dto;

import java.math.BigDecimal;
import java.time.Instant;
import java.time.LocalDate;

import com.claimpredictor.entity.Policy;
import com.claimpredictor.entity.PolicyStatus;

public record PolicyResponse(
        Long id,
        String insurer,
        String productName,
        String originalFilename,
        LocalDate startDate,
        LocalDate continuousCoverSince,
        BigDecimal sumInsured,
        PolicyStatus status,
        String analysisError,
        Instant createdAt) {

    public static PolicyResponse from(Policy p) {
        return new PolicyResponse(p.getId(), p.getInsurer(), p.getProductName(), p.getOriginalFilename(),
                p.getStartDate(), p.getContinuousCoverSince(), p.getSumInsured(), p.getStatus(),
                p.getAnalysisError(), p.getCreatedAt());
    }
}