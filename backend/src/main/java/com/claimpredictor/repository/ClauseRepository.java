package com.claimpredictor.repository;

import java.util.List;
import java.util.Optional;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import com.claimpredictor.entity.Clause;

public interface ClauseRepository extends JpaRepository<Clause, Long> {

    List<Clause> findByPolicyIdOrderByClauseIndexAsc(Long policyId);

    Optional<Clause> findByIdAndPolicyId(Long id, Long policyId);

    /** Bulk delete runs immediately, so it happens before the inserts that follow (see interview notes). */
    @Modifying(clearAutomatically = true, flushAutomatically = true)
    @Query("delete from Clause c where c.policyId = :policyId")
    void deleteAllByPolicyId(@Param("policyId") Long policyId);
}