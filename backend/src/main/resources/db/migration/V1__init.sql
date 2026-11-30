CREATE TABLE users (
    id            BIGSERIAL PRIMARY KEY,
    email         VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE policies (
    id           BIGSERIAL PRIMARY KEY,
    user_id      BIGINT        NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    insurer      VARCHAR(255),
    product_name VARCHAR(255),
    file_path    VARCHAR(500),
    start_date   DATE,
    sum_insured  NUMERIC(14, 2),
    status       VARCHAR(30)   NOT NULL DEFAULT 'UPLOADED',
    created_at   TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE TABLE clauses (
    id          BIGSERIAL PRIMARY KEY,
    policy_id   BIGINT      NOT NULL REFERENCES policies (id) ON DELETE CASCADE,
    page_no     INT,
    clause_text TEXT        NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE rules (
    id               BIGSERIAL PRIMARY KEY,
    policy_id        BIGINT       NOT NULL REFERENCES policies (id) ON DELETE CASCADE,
    rule_type        VARCHAR(40)  NOT NULL,
    rule_key         VARCHAR(100),
    numeric_value    NUMERIC(14, 2),
    text_value       VARCHAR(255),
    source_clause_id BIGINT REFERENCES clauses (id) ON DELETE SET NULL,
    confirmed        BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE estimates (
    id          BIGSERIAL PRIMARY KEY,
    policy_id   BIGINT      NOT NULL REFERENCES policies (id) ON DELETE CASCADE,
    input_json  JSONB       NOT NULL,
    result_json JSONB       NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);