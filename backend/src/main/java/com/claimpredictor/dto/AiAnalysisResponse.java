package com.claimpredictor.dto;

import java.math.BigDecimal;
import java.util.List;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonProperty;

/** The Python service's /analyze-policy response (snake_case JSON). */
@JsonIgnoreProperties(ignoreUnknown = true)
public record AiAnalysisResponse(
        @JsonProperty("page_count") int pageCount,
        @JsonProperty("clause_count") int clauseCount,
        @JsonProperty("clauses_sent") int clausesSent,
        List<Clause> clauses,
        List<Rule> rules,
        List<String> errors) {

    @JsonIgnoreProperties(ignoreUnknown = true)
    public record Clause(int index, String label, String section, int page, String text) {
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    public record Rule(
            @JsonProperty("rule_type") String ruleType,
            String key,
            BigDecimal value,
            String unit,
            String condition,
            @JsonProperty("condition_text") String conditionText,
            @JsonProperty("clause_index") int clauseIndex,
            List<String> evidence,
            String confidence,
            @JsonProperty("needs_review") boolean needsReview,
            @JsonProperty("review_reason") String reviewReason) {
    }
}