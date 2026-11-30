package com.claimpredictor.dto;

import java.math.BigDecimal;
import java.util.List;

import com.claimpredictor.entity.Clause;
import com.claimpredictor.entity.PolicyRule;

public record RuleResponse(
        Long id,
        String ruleType,
        String key,
        BigDecimal value,
        String unit,
        String condition,
        String conditionText,
        List<String> evidence,
        String confidence,
        boolean needsReview,
        String reviewReason,
        boolean confirmed,
        boolean edited,
        boolean rejected,
        SourceClause source) {

    public record SourceClause(int index, String label, String section, Integer page, String text) {
    }

    public static RuleResponse from(PolicyRule r, Clause clause) {
        SourceClause source = clause == null ? null
                : new SourceClause(clause.getClauseIndex(), clause.getLabel(), clause.getSection(),
                        clause.getPageNo(), clause.getClauseText());
        return new RuleResponse(r.getId(), r.getRuleType(), r.getRuleKey(), r.getNumericValue(), r.getUnit(),
                r.getConditionType(), r.getConditionText(), r.evidenceList(), r.getConfidence(),
                r.isNeedsReview(), r.getReviewReason(), r.isConfirmed(), r.isEdited(), r.isRejected(), source);
    }
}