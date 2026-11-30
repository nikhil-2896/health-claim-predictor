package com.claimpredictor.service;

import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import com.claimpredictor.config.AiServiceProperties;
import com.claimpredictor.dto.AiAnalysisResponse;
import com.claimpredictor.entity.Clause;
import com.claimpredictor.entity.Policy;
import com.claimpredictor.entity.PolicyRule;
import com.claimpredictor.entity.PolicyStatus;
import com.claimpredictor.exception.ConflictException;
import com.claimpredictor.exception.NotFoundException;
import com.claimpredictor.repository.ClauseRepository;
import com.claimpredictor.repository.PolicyRepository;
import com.claimpredictor.repository.PolicyRuleRepository;

@Component
public class AnalysisTransactions {

    private static final int MAX_MESSAGE = 500;

    private final PolicyRepository policyRepository;
    private final ClauseRepository clauseRepository;
    private final PolicyRuleRepository ruleRepository;
    private final Duration staleAfter;

    public AnalysisTransactions(PolicyRepository policyRepository, ClauseRepository clauseRepository,
                                PolicyRuleRepository ruleRepository, AiServiceProperties props) {
        this.policyRepository = policyRepository;
        this.clauseRepository = clauseRepository;
        this.ruleRepository = ruleRepository;
        this.staleAfter = Duration.ofMinutes(props.staleAfterMinutes());
    }

    /** Atomic UPLOADED/FAILED -> PROCESSING. Only one caller can win, even with double clicks. */
    @Transactional
    public void claim(Long userId, Long policyId) {
        Instant now = Instant.now();
        if (policyRepository.claimForAnalysis(policyId, userId, now, now.minus(staleAfter)) == 1) {
            return;
        }
        if (policyRepository.findByIdAndUserId(policyId, userId).isEmpty()) {
            throw new NotFoundException("Policy not found");
        }
        throw new ConflictException("This policy is already analyzed or is being analyzed");
    }

    @Transactional
    public void saveResult(Long policyId, AiAnalysisResponse response) {
        List<AiAnalysisResponse.Rule> rules = response.rules() == null ? List.of() : response.rules();
        List<String> errors = response.errors() == null ? List.of() : response.errors();

        if (rules.isEmpty()) {
            markFailed(policyId, errors.isEmpty()
                    ? "No rules could be found in this document. Is it a scanned PDF or the wrong file?"
                    : "The AI provider could not process the policy: " + String.join("; ", errors));
            return;
        }

        ruleRepository.deleteAllByPolicyId(policyId);
        clauseRepository.deleteAllByPolicyId(policyId);

        Policy policy = policyRepository.findById(policyId)
                .orElseThrow(() -> new NotFoundException("Policy not found"));

        List<Clause> clauses = new ArrayList<>();
        if (response.clauses() != null) {
            for (AiAnalysisResponse.Clause c : response.clauses()) {
                clauses.add(new Clause(policyId, c.index(), c.label(), c.section(), c.page(), c.text()));
            }
        }
        Map<Integer, Long> clauseIdByIndex = new HashMap<>();
        for (Clause saved : clauseRepository.saveAll(clauses)) {
            clauseIdByIndex.put(saved.getClauseIndex(), saved.getId());
        }

        List<PolicyRule> entities = rules.stream()
                .map(r -> new PolicyRule(policyId, r.ruleType(), r.key(), r.value(), r.unit(), r.condition(),
                        r.conditionText(), clauseIdByIndex.get(r.clauseIndex()), r.evidence(), r.confidence(),
                        r.needsReview(), r.reviewReason()))
                .toList();
        ruleRepository.saveAll(entities);

        policy.setStatus(PolicyStatus.READY_FOR_REVIEW);
        policy.setAnalysisError(errors.isEmpty() ? null : truncate("Partial result: " + String.join("; ", errors)));
    }

    @Transactional
    public void markFailed(Long policyId, String message) {
        policyRepository.findById(policyId).ifPresent(policy -> {
            policy.setStatus(PolicyStatus.FAILED);
            policy.setAnalysisError(truncate(message));
        });
    }

    private static String truncate(String message) {
        if (message == null) {
            return null;
        }
        return message.length() <= MAX_MESSAGE ? message : message.substring(0, MAX_MESSAGE);
    }
}