-- 抢券账本版本持久化；缓存缺失时不能仅按issued_count重置在途预占。
CREATE TABLE coupon_flash_runtime (
 campaign_id BIGINT UNSIGNED PRIMARY KEY,
 epoch CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL UNIQUE,
 state ENUM('PREPARING','READY','STOPPED') NOT NULL DEFAULT 'PREPARING',
 initial_count INT UNSIGNED NOT NULL,
 created_at_ms BIGINT UNSIGNED NOT NULL, updated_at_ms BIGINT UNSIGNED NOT NULL,
 FOREIGN KEY(campaign_id) REFERENCES coupon_campaigns(id),
 CHECK(initial_count<=100000000)
) ENGINE=InnoDB;
