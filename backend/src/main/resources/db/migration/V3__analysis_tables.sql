ALTER TABLE policies
    ADD COLUMN analysis_started_at TIMESTAMPTZ,
    ADD COLUMN analysis_error      TEXT;

-- clauses: keep the AI service's numbering so rules can point at their source clause
ALTER TABLE clauses
    ADD COLUMN clause_index INT          NOT NULL,
    ADD COLUMN label        VARCHAR(255),
    ADD COLUMN section      VARCHAR(255);

CREATE UNIQUE INDEX uq_clauses_policy_clause_index ON clauses (policy_id, clause_index);

-- rules: rule keys can be long sentences; evidence and review flags come from the AI service
ALTER TABLE rules
    ALTER COLUMN rule_key TYPE TEXT,
    DROP COLUMN text_value,
    ADD COLUMN unit           VARCHAR(40) NOT NULL DEFAULT 'NONE',
    ADD COLUMN condition_type VARCHAR(40) NOT NULL DEFAULT 'ALWAYS',
    ADD COLUMN condition_text TEXT,
    ADD COLUMN evidence       TEXT        NOT NULL DEFAULT '',
    ADD COLUMN confidence     VARCHAR(10) NOT NULL DEFAULT 'MEDIUM',
    ADD COLUMN needs_review   BOOLEAN     NOT NULL DEFAULT FALSE,
    ADD COLUMN review_reason  TEXT;

CREATE INDEX idx_rules_policy_id ON rules (policy_id);