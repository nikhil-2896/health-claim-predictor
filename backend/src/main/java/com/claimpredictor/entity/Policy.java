package com.claimpredictor.entity;

import java.math.BigDecimal;
import java.time.Instant;
import java.time.LocalDate;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

@Entity
@Table(name = "policies")
public class Policy {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "user_id", nullable = false)
    private Long userId;

    private String insurer;

    @Column(name = "product_name")
    private String productName;

    @Column(name = "original_filename")
    private String originalFilename;

    @Column(name = "file_path")
    private String filePath;

    @Column(name = "start_date")
    private LocalDate startDate;

    @Column(name = "continuous_cover_since")
    private LocalDate continuousCoverSince;

    @Column(name = "sum_insured", precision = 14, scale = 2)
    private BigDecimal sumInsured;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 30)
    private PolicyStatus status;

    @Column(name = "analysis_started_at")
    private Instant analysisStartedAt;

    @Column(name = "analysis_error", columnDefinition = "text")
    private String analysisError;

    @Column(name = "confirmed_at")
    private Instant confirmedAt;

    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    protected Policy() {
    }

    public Policy(Long userId, String insurer, String productName, String originalFilename, String filePath) {
        this.userId = userId;
        this.insurer = insurer;
        this.productName = productName;
        this.originalFilename = originalFilename;
        this.filePath = filePath;
        this.status = PolicyStatus.UPLOADED;
        this.createdAt = Instant.now();
    }

    public Long getId() {
        return id;
    }

    public Long getUserId() {
        return userId;
    }

    public String getInsurer() {
        return insurer;
    }

    public String getProductName() {
        return productName;
    }

    public String getOriginalFilename() {
        return originalFilename;
    }

    public String getFilePath() {
        return filePath;
    }

    public LocalDate getStartDate() {
        return startDate;
    }

    public LocalDate getContinuousCoverSince() {
        return continuousCoverSince;
    }

    public BigDecimal getSumInsured() {
        return sumInsured;
    }

    public PolicyStatus getStatus() {
        return status;
    }

    public Instant getAnalysisStartedAt() {
        return analysisStartedAt;
    }

    public String getAnalysisError() {
        return analysisError;
    }

    public Instant getConfirmedAt() {
        return confirmedAt;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }

    public void setInsurer(String insurer) {
        this.insurer = insurer;
    }

    public void setProductName(String productName) {
        this.productName = productName;
    }

    public void setStartDate(LocalDate startDate) {
        this.startDate = startDate;
    }

    public void setContinuousCoverSince(LocalDate continuousCoverSince) {
        this.continuousCoverSince = continuousCoverSince;
    }

    public void setSumInsured(BigDecimal sumInsured) {
        this.sumInsured = sumInsured;
    }

    public void setStatus(PolicyStatus status) {
        this.status = status;
    }

    public void setAnalysisStartedAt(Instant analysisStartedAt) {
        this.analysisStartedAt = analysisStartedAt;
    }

    public void setAnalysisError(String analysisError) {
        this.analysisError = analysisError;
    }

    public void setConfirmedAt(Instant confirmedAt) {
        this.confirmedAt = confirmedAt;
    }
}