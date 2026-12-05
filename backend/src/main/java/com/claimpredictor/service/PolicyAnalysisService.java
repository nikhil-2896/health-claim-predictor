package com.claimpredictor.service;

import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.stream.Collectors;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.core.task.TaskRejectedException;
import org.springframework.scheduling.concurrent.ThreadPoolTaskExecutor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.claimpredictor.client.AiServiceClient;
import com.claimpredictor.dto.AiAnalysisResponse;
import com.claimpredictor.dto.PolicyResponse;
import com.claimpredictor.dto.RuleResponse;
import com.claimpredictor.entity.Clause;
import com.claimpredictor.entity.Policy;
import com.claimpredictor.entity.PolicyStatus;
import com.claimpredictor.exception.AiServiceException;
import com.claimpredictor.exception.ConflictException;
import com.claimpredictor.exception.NotFoundException;
import com.claimpredictor.exception.TooManyRequestsException;
import com.claimpredictor.repository.ClauseRepository;
import com.claimpredictor.repository.PolicyRepository;
import com.claimpredictor.repository.PolicyRuleRepository;
import com.claimpredictor.security.RateLimiter;

@Service
public class PolicyAnalysisService {

    private static final Logger log = LoggerFactory.getLogger(PolicyAnalysisService.class);
    private static final String BUSY = "Server is busy, please try again in a minute";

    private final PolicyRepository policyRepository;
    private final ClauseRepository clauseRepository;
    private final PolicyRuleRepository ruleRepository;
    private final AnalysisTransactions transactions;
    private final AiServiceClient aiClient;
    private final FileStorageService storage;
    private final ThreadPoolTaskExecutor executor;
    private final RateLimiter analyzeLimiter = new RateLimiter(10, Duration.ofHours(1));

    public PolicyAnalysisService(PolicyRepository policyRepository, ClauseRepository clauseRepository,
                                 PolicyRuleRepository ruleRepository, AnalysisTransactions transactions,
                                 AiServiceClient aiClient, FileStorageService storage,
                                 @Qualifier("analysisExecutor") ThreadPoolTaskExecutor executor) {
        this.policyRepository = policyRepository;
        this.clauseRepository = clauseRepository;
        this.ruleRepository = ruleRepository;
        this.transactions = transactions;
        this.aiClient = aiClient;
        this.storage = storage;
        this.executor = executor;
    }

    /** Claims the policy and starts the background job. Returns immediately. */
    public PolicyResponse start(Long userId, Long policyId) {
        if (policyRepository.existsByUserIdAndStatus(userId, PolicyStatus.PROCESSING)) {
            throw new ConflictException("Wait for your current policy analysis to finish before starting another");
        }
        long retryAfter = analyzeLimiter.tryAcquire("analyze:" + userId);
        if (retryAfter > 0) {
            throw new TooManyRequestsException("Too many analysis requests. Try again later.", retryAfter);
        }
        transactions.claim(userId, policyId);
        try {
            executor.execute(() -> process(policyId));
        } catch (TaskRejectedException e) {
            transactions.markFailed(policyId, BUSY);
            throw new ConflictException(BUSY);
        }
        return policyRepository.findByIdAndUserId(policyId, userId)
                .map(PolicyResponse::from)
                .orElseThrow(() -> new NotFoundException("Policy not found"));
    }

    /** Runs on a worker thread. No database transaction is open while the AI call runs. */
    void process(Long policyId) {
        try {
            Policy policy = policyRepository.findById(policyId)
                    .orElseThrow(() -> new NotFoundException("Policy not found"));
            AiAnalysisResponse response = aiClient.analyzePolicy(storage.resolve(policy.getFilePath()));
            transactions.saveResult(policyId, response);
            log.info("Analysis of policy {} finished", policyId);
        } catch (AiServiceException e) {
            log.warn("Analysis of policy {} failed: {}", policyId, e.getMessage());
            fail(policyId, e.getMessage());
        } catch (RuntimeException e) {
            log.error("Analysis of policy {} failed unexpectedly", policyId, e);
            fail(policyId, "Analysis failed unexpectedly");
        }
    }

    private void fail(Long policyId, String message) {
        try {
            transactions.markFailed(policyId, message);
        } catch (RuntimeException e) {
            log.error("Could not mark policy {} as failed", policyId, e);
        }
    }

    @Transactional(readOnly = true)
    public List<RuleResponse> rules(Long userId, Long policyId) {
        policyRepository.findByIdAndUserId(policyId, userId)
                .orElseThrow(() -> new NotFoundException("Policy not found"));
        Map<Long, Clause> clauses = clauseRepository.findByPolicyIdOrderByClauseIndexAsc(policyId).stream()
                .collect(Collectors.toMap(Clause::getId, Function.identity()));
        return ruleRepository.findByPolicyIdOrderByIdAsc(policyId).stream()
                .map(r -> RuleResponse.from(r, clauses.get(r.getSourceClauseId())))
                .toList();
    }
}