-- 抢券消费终态栅栏；与发券同事务，Redis镜像失败仍可重试，失败后不可晚到发券。
CREATE TABLE coupon_reservation_results (
 reservation_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin PRIMARY KEY,
 request_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL UNIQUE,
 campaign_id BIGINT UNSIGNED NOT NULL, user_id BIGINT UNSIGNED NOT NULL,
 epoch CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
 payload_hash CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
 state ENUM('SUCCEEDED','FAILED') NOT NULL, failure_code VARCHAR(80),
 user_coupon_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin,
 mirrored BOOLEAN NOT NULL DEFAULT FALSE,
 created_at_ms BIGINT UNSIGNED NOT NULL,
 KEY coupon_result_mirror(mirrored,created_at_ms,reservation_id),
 FOREIGN KEY(campaign_id) REFERENCES coupon_campaigns(id), FOREIGN KEY(user_id) REFERENCES users(id),
 FOREIGN KEY(user_coupon_id) REFERENCES user_coupons(id)
) ENGINE=InnoDB;
