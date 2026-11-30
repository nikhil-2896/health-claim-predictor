ALTER TABLE policies ADD COLUMN original_filename VARCHAR(255);

CREATE INDEX idx_policies_user_id ON policies (user_id);