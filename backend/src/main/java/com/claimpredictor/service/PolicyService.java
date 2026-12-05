package com.claimpredictor.service;

import java.util.List;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;

import com.claimpredictor.dto.PolicyResponse;
import com.claimpredictor.entity.Policy;
import com.claimpredictor.exception.ConflictException;
import com.claimpredictor.exception.NotFoundException;
import com.claimpredictor.repository.PolicyRepository;

@Service
public class PolicyService {

    private final PolicyRepository policyRepository;
    private final FileStorageService storage;
    private final int maxPoliciesPerUser;

    public PolicyService(PolicyRepository policyRepository, FileStorageService storage,
                         @Value("${app.storage.max-policies-per-user:25}") int maxPoliciesPerUser) {
        this.policyRepository = policyRepository;
        this.storage = storage;
        this.maxPoliciesPerUser = maxPoliciesPerUser;
    }

    @Transactional
    public PolicyResponse upload(Long userId, MultipartFile file, String insurer, String productName) {
        if (policyRepository.countByUserId(userId) >= maxPoliciesPerUser) {
            throw new ConflictException("Maximum of " + maxPoliciesPerUser + " policies reached. Delete one first.");
        }
        String path = storage.store(userId, file);
        try {
            Policy policy = new Policy(userId, clean(insurer), clean(productName),
                    displayName(file.getOriginalFilename()), path);
            return PolicyResponse.from(policyRepository.saveAndFlush(policy));
        } catch (RuntimeException e) {
            storage.delete(path);
            throw e;
        }
    }

    @Transactional(readOnly = true)
    public List<PolicyResponse> list(Long userId) {
        return policyRepository.findByUserIdOrderByCreatedAtDesc(userId).stream()
                .map(PolicyResponse::from)
                .toList();
    }

    @Transactional(readOnly = true)
    public PolicyResponse get(Long userId, Long policyId) {
        return PolicyResponse.from(findOwned(userId, policyId));
    }

    @Transactional
    public void delete(Long userId, Long policyId) {
        Policy policy = findOwned(userId, policyId);
        policyRepository.delete(policy);
        storage.delete(policy.getFilePath());
    }

    /** Ownership check: a policy that belongs to someone else looks exactly like one that does not exist. */
    private Policy findOwned(Long userId, Long policyId) {
        return policyRepository.findByIdAndUserId(policyId, userId)
                .orElseThrow(() -> new NotFoundException("Policy not found"));
    }

    private static String clean(String value) {
        if (value == null || value.isBlank()) {
            return null;
        }
        String trimmed = value.trim();
        return trimmed.length() > 255 ? trimmed.substring(0, 255) : trimmed;
    }

    private static String displayName(String original) {
        if (original == null || original.isBlank()) {
            return "policy.pdf";
        }
        String name = original.substring(Math.max(original.lastIndexOf('/'), original.lastIndexOf('\\')) + 1);
        return name.length() > 255 ? name.substring(0, 255) : name;
    }
}