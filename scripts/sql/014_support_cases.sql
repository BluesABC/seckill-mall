-- 售后申请和人工工单不等同于支付成功；用户身份只取自认证会话。
CREATE TABLE support_cases (
 id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin PRIMARY KEY,
 user_id BIGINT UNSIGNED NOT NULL,
 order_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin,
 kind ENUM('REFUND','RETURN','HUMAN') NOT NULL,
 state ENUM('SUBMITTED','APPROVED','REJECTED','RETURNING','RECEIVED','REFUND_PENDING','CLOSED') NOT NULL DEFAULT 'SUBMITTED',
 reason VARCHAR(500) NOT NULL,
 retry_key CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
 return_address VARCHAR(500), carrier VARCHAR(60), tracking VARCHAR(100),
 created_at_ms BIGINT UNSIGNED NOT NULL, updated_at_ms BIGINT UNSIGNED NOT NULL,
 UNIQUE KEY support_retry(user_id,retry_key), FOREIGN KEY(user_id) REFERENCES users(id)
) ENGINE=InnoDB;
CREATE TABLE support_case_events (
 id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
 case_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
 actor_id BIGINT UNSIGNED NOT NULL, state VARCHAR(30) NOT NULL,
 created_at_ms BIGINT UNSIGNED NOT NULL,
 FOREIGN KEY(case_id) REFERENCES support_cases(id)
) ENGINE=InnoDB;
