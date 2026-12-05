package com.claimpredictor.repository;

import java.time.Instant;
import java.util.List;
import java.util.Optional;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import com.claimpredictor.entity.Policy;
import com.claimpredictor.entity.PolicyStatus;

import jakarta.persistence.LockModeType;

public interface PolicyRepository extends JpaRepository<Policy, Long> {

    List<Policy> findByUserIdOrderByCreatedAtDesc(Long userId);

    long countByUserId(Long userId);

    boolean existsByUserIdAndStatus(Long userId, PolicyStatus status);

    Optional<Policy> findByIdAndUserId(Long id, Long userId);

    /** Row lock (SELECT ... FOR UPDATE): serializes rule edits and the final confirm for one policy. */
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select p from Policy p where p.id = :id and p.userId = :userId")
    Optional<Policy> findForUpdate(@Param("id") Long id, @Param("userId") Long userId);

    /**
     * Atomically claims a policy for analysis. Returns 1 if this caller won, 0 otherwise.
     * Allowed from UPLOADED or FAILED, or from PROCESSING when that has been stuck for longer
     * than staleBefore (for example the server crashed mid-analysis).
     */
    @Modifying(clearAutomatically = true, flushAutomatically = true)
    @Query("""
            update Policy p
               set p.status = com.claimpredictor.entity.PolicyStatus.PROCESSING,
                   p.analysisStartedAt = :now,
                   p.analysisError = null
             where p.id = :id
               and p.userId = :userId
               and (p.status in (com.claimpredictor.entity.PolicyStatus.UPLOADED,
                                 com.claimpredictor.entity.PolicyStatus.FAILED)
                    or (p.status = com.claimpredictor.entity.PolicyStatus.PROCESSING
                        and p.analysisStartedAt < :staleBefore))
            """)
    int claimForAnalysis(@Param("id") Long id, @Param("userId") Long userId,
                         @Param("now") Instant now, @Param("staleBefore") Instant staleBefore);
}