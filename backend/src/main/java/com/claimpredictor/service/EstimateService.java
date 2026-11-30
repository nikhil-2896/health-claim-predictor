package com.claimpredictor.service;

import java.time.LocalDate;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.TreeMap;
import java.util.TreeSet;
import java.util.stream.Collectors;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.claimpredictor.dto.EstimateRequest;
import com.claimpredictor.dto.EstimateResponse;
import com.claimpredictor.dto.RuleResponse;
import com.claimpredictor.dto.TreatmentOption;
import com.claimpredictor.engine.BreakdownLine;
import com.claimpredictor.engine.ClaimCalculator;
import com.claimpredictor.engine.ClaimInput;
import com.claimpredictor.engine.ClaimResult;
import com.claimpredictor.entity.Clause;
import com.claimpredictor.entity.Policy;
import com.claimpredictor.entity.PolicyRule;
import com.claimpredictor.entity.PolicyStatus;
import com.claimpredictor.exception.BadRequestException;
import com.claimpredictor.exception.ConflictException;
import com.claimpredictor.exception.NotFoundException;
import com.claimpredictor.mapping.MappedRules;
import com.claimpredictor.mapping.RuleData;
import com.claimpredictor.mapping.RuleMapper;
import com.claimpredictor.mapping.TreatmentAliases;
import com.claimpredictor.repository.ClauseRepository;
import com.claimpredictor.repository.PolicyRepository;
import com.claimpredictor.repository.PolicyRuleRepository;

@Service
public class EstimateService {

    private static final Set<String> TREATMENT_RULE_TYPES = Set.of("SUBLIMIT", "SPECIFIC_WAITING", "EXCLUSION");

    private final PolicyRepository policyRepository;
    private final PolicyRuleRepository ruleRepository;
    private final ClauseRepository clauseRepository;
    private final ClaimCalculator calculator;

    public EstimateService(PolicyRepository policyRepository, PolicyRuleRepository ruleRepository,
                           ClauseRepository clauseRepository, ClaimCalculator calculator) {
        this.policyRepository = policyRepository;
        this.ruleRepository = ruleRepository;
        this.clauseRepository = clauseRepository;
        this.calculator = calculator;
    }

    /** The dropdown: every treatment name this policy says something about. */
    @Transactional(readOnly = true)
    public List<TreatmentOption> treatments(Long userId, Long policyId) {
        confirmedPolicy(userId, policyId);
        Map<String, Set<String>> typesByName = new TreeMap<>();
        for (PolicyRule rule : activeRules(policyId)) {
            if (!TREATMENT_RULE_TYPES.contains(rule.getRuleType()) || rule.getRuleKey() == null) {
                continue;
            }
            if ("SUBLIMIT".equals(rule.getRuleType()) && TreatmentAliases.isExpenseCategory(rule.getRuleKey())) {
                continue;
            }
            for (String alias : TreatmentAliases.of(rule.getRuleKey())) {
                typesByName.computeIfAbsent(alias, k -> new TreeSet<>()).add(rule.getRuleType());
            }
        }
        return typesByName.entrySet().stream()
                .map(e -> new TreatmentOption(e.getKey(), List.copyOf(e.getValue())))
                .toList();
    }

    @Transactional(readOnly = true)
    public EstimateResponse estimate(Long userId, Long policyId, EstimateRequest request) {
        Policy policy = confirmedPolicy(userId, policyId);
        LocalDate coverSince = policy.getContinuousCoverSince() != null
                ? policy.getContinuousCoverSince()
                : policy.getStartDate();
        if (request.admissionDate().isBefore(coverSince)) {
            throw new BadRequestException("admissionDate is before your cover started (" + coverSince + ")");
        }

        boolean accident = Boolean.TRUE.equals(request.accident());
        boolean preExisting = Boolean.TRUE.equals(request.preExistingCondition());
        String treatment = TreatmentAliases.normalize(request.treatment());

        List<RuleData> data = activeRules(policyId).stream().map(EstimateService::toData).toList();
        MappedRules mapped = RuleMapper.map(data, policy.getSumInsured(), treatment, accident);

        ClaimInput input = new ClaimInput(treatment, accident, request.networkHospital(), preExisting,
                coverSince, request.admissionDate(), request.daysInHospital(), request.roomRentPerDay(),
                request.proportionalExpenses(), request.otherExpenses(), request.nonPayableAmount());
        ClaimResult result = calculator.calculate(mapped.ruleSet(), input);

        List<String> notes = new ArrayList<>(mapped.notes());
        if (!mapped.treatmentMatched()) {
            notes.add(0, "No rule in this policy is specific to '" + treatment
                    + "', so only the general rules (co-pay, waiting periods, room limit) were applied.");
        }

        Set<Long> clauseIds = result.breakdown().stream()
                .map(BreakdownLine::sourceClauseId)
                .filter(Objects::nonNull)
                .collect(Collectors.toSet());
        Map<Long, RuleResponse.SourceClause> sources = new LinkedHashMap<>();
        for (Clause clause : clauseRepository.findAllById(clauseIds)) {
            sources.put(clause.getId(), new RuleResponse.SourceClause(clause.getClauseIndex(), clause.getLabel(),
                    clause.getSection(), clause.getPageNo(), clause.getClauseText()));
        }

        return new EstimateResponse(result.billedTotal(), result.insurerPays(), result.userPays(),
                result.rejected(), mapped.treatmentMatched(), result.breakdown(), sources, notes);
    }

    private Policy confirmedPolicy(Long userId, Long policyId) {
        Policy policy = policyRepository.findByIdAndUserId(policyId, userId)
                .orElseThrow(() -> new NotFoundException("Policy not found"));
        if (policy.getStatus() != PolicyStatus.CONFIRMED) {
            throw new ConflictException("Confirm the policy's rules before estimating a claim (current status: "
                    + policy.getStatus() + ")");
        }
        return policy;
    }

    private List<PolicyRule> activeRules(Long policyId) {
        return ruleRepository.findByPolicyIdOrderByIdAsc(policyId).stream()
                .filter(r -> r.isConfirmed() && !r.isRejected())
                .toList();
    }

    /** hasException relies on the wording of the review reason written by the AI service's risk flags. */
    private static RuleData toData(PolicyRule r) {
        boolean hasException = r.getReviewReason() != null && r.getReviewReason().toLowerCase().contains("exception");
        return new RuleData(r.getId(), r.getRuleType(), r.getRuleKey(), r.getNumericValue(), r.getUnit(),
                r.getConditionType(), r.getConditionText(), r.getSourceClauseId(), hasException);
    }
}