CREATE TABLE wechat_login_accounts (
  user_id BIGINT UNSIGNED PRIMARY KEY,
  app_id VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  open_id VARCHAR(128) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  UNIQUE KEY wechat_subject (app_id,open_id),
  FOREIGN KEY (user_id) REFERENCES users(id)
);
