package com.claimpredictor.service;

import java.math.BigDecimal;
import java.time.Instant;
import java.time.LocalDate;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.claimpredictor.dto.ConfirmPolicyRequest;
import com.claimpredictor.dto.PolicyResponse;
import com.claimpredictor.dto.RuleResponse;
import com.claimpredictor.dto.RuleUpdateRequest;
import com.claimpredictor.entity.Clause;
import com.claimpredictor.entity.Policy;
import com.claimpredictor.entity.PolicyRule;
import com.claimpredictor.entity.PolicyStatus;
import com.claimpredictor.exception.BadRequestException;
import com.claimpredictor.exception.ConflictException;
import com.claimpredictor.exception.NotFoundException;
import com.claimpredictor.repository.ClauseRepository;
import com.claimpredictor.repository.PolicyRepository;
import com.claimpredictor.repository.PolicyRuleRepository;

@Service
public class ReviewService {

    private final PolicyRepository policyRepository;
    private final PolicyRuleRepository ruleRepository;
    private final ClauseRepository clauseRepository;

    public ReviewService(PolicyRepository policyRepository, PolicyRuleRepository ruleRepository,
                         ClauseRepository clauseRepository) {
        this.policyRepository = policyRepository;
        this.ruleRepository = ruleRepository;
        this.clauseRepository = clauseRepository;
    }

    /** Confirm, correct or reject one rule. Changing any field counts as an edit and confirms the rule. */
    @Transactional
    public RuleResponse updateRule(Long userId, Long policyId, Long ruleId, RuleUpdateRequest request) {
        if (request.hasNoChanges()) {
            throw new BadRequestException("Nothing to update");
        }
        Policy policy = lockOwnedPolicy(userId, policyId);
        requireReviewable(policy);
        PolicyRule rule = ruleRepository.findByIdAndPolicyId(ruleId, policyId)
                .orElseThrow(() -> new NotFoundException("Rule not found"));

        boolean changed = false;
        if (request.key() != null) {
            String key = request.key().trim().toLowerCase();
            if (key.isEmpty()) {
                throw new BadRequestException("key cannot be empty");
            }
            changed |= !key.equals(rule.getRuleKey());
            rule.setRuleKey(key);
        }
        if (request.value() != null) {
            BigDecimal old = rule.getNumericValue();
            changed |= old == null || old.compareTo(request.value()) != 0;
            rule.setNumericValue(request.value());
        }
        if (request.unit() != null) {
            String unit = request.unit().name();
            changed |= !unit.equals(rule.getUnit());
            rule.setUnit(unit);
        }
        if (request.condition() != null) {
            String condition = request.condition().name();
            changed |= !condition.equals(rule.getConditionType());
            rule.setConditionType(condition);
        }
        if (changed) {
            rule.setEdited(true);
            rule.setConfirmed(true);
        }

        if (request.rejected() != null) {
            rule.setRejected(request.rejected());
            if (request.rejected()) {
                rule.setConfirmed(false);
            }
        }
        if (request.confirmed() != null) {
            rule.setConfirmed(request.confirmed() && !rule.isRejected());
        }
        return RuleResponse.from(rule, clauseOf(rule));
    }

    /** Locks the reviewed rules in. Every flagged rule must have been confirmed, edited or rejected first. */
    @Transactional
    public PolicyResponse confirm(Long userId, Long policyId, ConfirmPolicyRequest request) {
        Policy policy = lockOwnedPolicy(userId, policyId);
        requireReviewable(policy);

        LocalDate coverSince = request.continuousCoverSince() == null
                ? request.startDate()
                : request.continuousCoverSince();
        if (coverSince.isAfter(request.startDate())) {
            throw new BadRequestException("continuousCoverSince cannot be after startDate");
        }

        long pending = ruleRepository.countByPolicyIdAndNeedsReviewTrueAndConfirmedFalseAndRejectedFalse(policyId);
        if (pending > 0) {
            throw new ConflictException(pending + " flagged rule(s) still need your review");
        }
        if (ruleRepository.countByPolicyIdAndRejectedFalse(policyId) == 0) {
            throw new BadRequestException("Every rule was rejected, so there is nothing to confirm");
        }

        ruleRepository.confirmAllActive(policyId);
        policy.setStartDate(request.startDate());
        policy.setContinuousCoverSince(coverSince);
        policy.setSumInsured(request.sumInsured());
        policy.setStatus(PolicyStatus.CONFIRMED);
        policy.setConfirmedAt(Instant.now());
        return PolicyResponse.from(policy);
    }

    private Policy lockOwnedPolicy(Long userId, Long policyId) {
        return policyRepository.findForUpdate(policyId, userId)
                .orElseThrow(() -> new NotFoundException("Policy not found"));
    }

    private static void requireReviewable(Policy policy) {
        if (policy.getStatus() != PolicyStatus.READY_FOR_REVIEW) {
            throw new ConflictException(
                    "Rules can only be changed while the policy is ready for review (current status: "
                            + policy.getStatus() + ")");
        }
    }

    private Clause clauseOf(PolicyRule rule) {
        return rule.getSourceClauseId() == null
                ? null
                : clauseRepository.findByIdAndPolicyId(rule.getSourceClauseId(), rule.getPolicyId()).orElse(null);
    }
}