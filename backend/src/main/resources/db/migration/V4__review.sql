ALTER TABLE rules
    ADD COLUMN edited   BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN rejected BOOLEAN NOT NULL DEFAULT FALSE;

-- waiting periods count from the first policy with the insurer, which matters for renewals
ALTER TABLE policies
    ADD COLUMN continuous_cover_since DATE,
    ADD COLUMN confirmed_at           TIMESTAMPTZ;