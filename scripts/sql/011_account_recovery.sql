ALTER TABLE users ADD COLUMN recovery_email VARCHAR(254) CHARACTER SET ascii COLLATE ascii_bin NULL UNIQUE;

CREATE TABLE account_mail_tokens (
  user_id BIGINT UNSIGNED NOT NULL,
  purpose ENUM('VERIFY','RESET') NOT NULL,
  digest CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL UNIQUE,
  email VARCHAR(254) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  expires_at_ms BIGINT NOT NULL,
  PRIMARY KEY (user_id, purpose),
  FOREIGN KEY (user_id) REFERENCES users(id)
);
