-- 到账通知与发券分离；SENT表示已持久写入站内收件箱，不表示用户已阅读。
CREATE TABLE coupon_notifications (
 id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin PRIMARY KEY,
 user_id BIGINT UNSIGNED NOT NULL,
 user_coupon_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
 title VARCHAR(100) NOT NULL, created_at_ms BIGINT UNSIGNED NOT NULL, read_at_ms BIGINT UNSIGNED,
 KEY coupon_notification_owner(user_id,created_at_ms,id),
 FOREIGN KEY(id) REFERENCES coupon_outbox(id), FOREIGN KEY(user_id) REFERENCES users(id),
 FOREIGN KEY(user_coupon_id) REFERENCES user_coupons(id)
) ENGINE=InnoDB;
