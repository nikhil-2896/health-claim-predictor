package com.claimpredictor.entity;

import java.time.Instant;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

@Entity
@Table(name = "clauses")
public class Clause {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "policy_id", nullable = false)
    private Long policyId;

    @Column(name = "clause_index", nullable = false)
    private int clauseIndex;

    @Column(length = 255)
    private String label;

    @Column(length = 255)
    private String section;

    @Column(name = "page_no")
    private Integer pageNo;

    @Column(name = "clause_text", nullable = false, columnDefinition = "text")
    private String clauseText;

    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    protected Clause() {
    }

    public Clause(Long policyId, int clauseIndex, String label, String section, Integer pageNo, String clauseText) {
        this.policyId = policyId;
        this.clauseIndex = clauseIndex;
        this.label = label;
        this.section = section;
        this.pageNo = pageNo;
        this.clauseText = clauseText;
        this.createdAt = Instant.now();
    }

    public Long getId() {
        return id;
    }

    public Long getPolicyId() {
        return policyId;
    }

    public int getClauseIndex() {
        return clauseIndex;
    }

    public String getLabel() {
        return label;
    }

    public String getSection() {
        return section;
    }

    public Integer getPageNo() {
        return pageNo;
    }

    public String getClauseText() {
        return clauseText;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }
}