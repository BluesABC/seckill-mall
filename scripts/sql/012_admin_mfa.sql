CREATE TABLE admin_mfa (
  user_id BIGINT UNSIGNED PRIMARY KEY,
  secret VARBINARY(64) NOT NULL,
  enabled BOOLEAN NOT NULL DEFAULT FALSE,
  last_step BIGINT NOT NULL DEFAULT -1,
  pending_until_ms BIGINT NOT NULL,
  FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE admin_mfa_recovery (
  user_id BIGINT UNSIGNED NOT NULL,
  digest CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  PRIMARY KEY (user_id,digest),
  FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE admin_auth_audit (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT UNSIGNED NOT NULL,
  event VARCHAR(32) NOT NULL,
  created_at_ms BIGINT NOT NULL,
  INDEX (user_id,created_at_ms),
  FOREIGN KEY (user_id) REFERENCES users(id)
);
