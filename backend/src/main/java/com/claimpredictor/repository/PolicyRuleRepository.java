package com.claimpredictor.repository;

import java.util.List;
import java.util.Optional;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import com.claimpredictor.entity.PolicyRule;

public interface PolicyRuleRepository extends JpaRepository<PolicyRule, Long> {

    List<PolicyRule> findByPolicyIdOrderByIdAsc(Long policyId);

    Optional<PolicyRule> findByIdAndPolicyId(Long id, Long policyId);

    /** Flagged rules the user has not decided on yet. */
    long countByPolicyIdAndNeedsReviewTrueAndConfirmedFalseAndRejectedFalse(Long policyId);

    long countByPolicyIdAndRejectedFalse(Long policyId);

    /** Accepts every rule that was not rejected. Callers have already checked nothing flagged is pending. */
    @Modifying(flushAutomatically = true)
    @Query("update PolicyRule r set r.confirmed = true where r.policyId = :policyId and r.rejected = false")
    int confirmAllActive(@Param("policyId") Long policyId);

    @Modifying(clearAutomatically = true, flushAutomatically = true)
    @Query("delete from PolicyRule r where r.policyId = :policyId")
    void deleteAllByPolicyId(@Param("policyId") Long policyId);
}