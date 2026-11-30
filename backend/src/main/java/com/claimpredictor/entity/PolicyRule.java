package com.claimpredictor.entity;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.List;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

@Entity
@Table(name = "rules")
public class PolicyRule {

    /** Evidence quotes are stored in one text column, joined with this control character. */
    private static final String SEPARATOR = "\u001F";

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "policy_id", nullable = false)
    private Long policyId;

    @Column(name = "rule_type", nullable = false, length = 40)
    private String ruleType;

    @Column(name = "rule_key", columnDefinition = "text")
    private String ruleKey;

    @Column(name = "numeric_value", precision = 14, scale = 2)
    private BigDecimal numericValue;

    @Column(nullable = false, length = 40)
    private String unit;

    @Column(name = "condition_type", nullable = false, length = 40)
    private String conditionType;

    @Column(name = "condition_text", columnDefinition = "text")
    private String conditionText;

    @Column(name = "source_clause_id")
    private Long sourceClauseId;

    @Column(nullable = false, columnDefinition = "text")
    private String evidence;

    @Column(nullable = false, length = 10)
    private String confidence;

    @Column(name = "needs_review", nullable = false)
    private boolean needsReview;

    @Column(name = "review_reason", columnDefinition = "text")
    private String reviewReason;

    @Column(nullable = false)
    private boolean confirmed;

    @Column(nullable = false)
    private boolean edited;

    @Column(nullable = false)
    private boolean rejected;

    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    protected PolicyRule() {
    }

    public PolicyRule(Long policyId, String ruleType, String ruleKey, BigDecimal numericValue, String unit,
                      String conditionType, String conditionText, Long sourceClauseId, List<String> evidence,
                      String confidence, boolean needsReview, String reviewReason) {
        this.policyId = policyId;
        this.ruleType = ruleType;
        this.ruleKey = ruleKey;
        this.numericValue = numericValue;
        this.unit = unit;
        this.conditionType = conditionType;
        this.conditionText = conditionText;
        this.sourceClauseId = sourceClauseId;
        this.evidence = evidence == null ? "" : String.join(SEPARATOR, evidence);
        this.confidence = confidence;
        this.needsReview = needsReview;
        this.reviewReason = reviewReason;
        this.confirmed = false;
        this.edited = false;
        this.rejected = false;
        this.createdAt = Instant.now();
    }

    public List<String> evidenceList() {
        return evidence.isEmpty() ? List.of() : List.of(evidence.split(SEPARATOR, -1));
    }

    public Long getId() {
        return id;
    }

    public Long getPolicyId() {
        return policyId;
    }

    public String getRuleType() {
        return ruleType;
    }

    public String getRuleKey() {
        return ruleKey;
    }

    public BigDecimal getNumericValue() {
        return numericValue;
    }

    public String getUnit() {
        return unit;
    }

    public String getConditionType() {
        return conditionType;
    }

    public String getConditionText() {
        return conditionText;
    }

    public Long getSourceClauseId() {
        return sourceClauseId;
    }

    public String getConfidence() {
        return confidence;
    }

    public boolean isNeedsReview() {
        return needsReview;
    }

    public String getReviewReason() {
        return reviewReason;
    }

    public boolean isConfirmed() {
        return confirmed;
    }

    public boolean isEdited() {
        return edited;
    }

    public boolean isRejected() {
        return rejected;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }

    public void setRuleKey(String ruleKey) {
        this.ruleKey = ruleKey;
    }

    public void setNumericValue(BigDecimal numericValue) {
        this.numericValue = numericValue;
    }

    public void setUnit(String unit) {
        this.unit = unit;
    }

    public void setConditionType(String conditionType) {
        this.conditionType = conditionType;
    }

    public void setConfirmed(boolean confirmed) {
        this.confirmed = confirmed;
    }

    public void setEdited(boolean edited) {
        this.edited = edited;
    }

    public void setRejected(boolean rejected) {
        this.rejected = rejected;
    }
}