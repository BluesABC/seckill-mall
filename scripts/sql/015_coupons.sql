-- 优惠券持久账本；整数分/Unix毫秒，旧订单保持零优惠，不改变原amount_fen支付语义。
CREATE TABLE coupon_templates (
 id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
 title VARCHAR(100) NOT NULL, rule_version INT UNSIGNED NOT NULL DEFAULT 1,
 kind ENUM('AMOUNT','THRESHOLD') NOT NULL,
 threshold_fen BIGINT UNSIGNED NOT NULL, face_fen BIGINT UNSIGNED NOT NULL,
 scope_kind ENUM('ALL','GOODS','CATEGORY') NOT NULL,
 allow_seckill BOOLEAN NOT NULL DEFAULT FALSE,
 valid_from_ms BIGINT UNSIGNED NOT NULL, valid_until_ms BIGINT UNSIGNED NOT NULL,
 created_by BIGINT UNSIGNED NOT NULL, created_at_ms BIGINT UNSIGNED NOT NULL,
 FOREIGN KEY(created_by) REFERENCES users(id),
 CHECK(face_fen>0 AND face_fen<=9223372036854775807),
 CHECK(threshold_fen<=9223372036854775807),
 CHECK(kind<>'AMOUNT' OR threshold_fen=0), CHECK(valid_until_ms>valid_from_ms)
) ENGINE=InnoDB;
CREATE TABLE coupon_scopes (
 template_id BIGINT UNSIGNED NOT NULL, target VARCHAR(200) NOT NULL,
 PRIMARY KEY(template_id,target), FOREIGN KEY(template_id) REFERENCES coupon_templates(id)
) ENGINE=InnoDB;
CREATE TABLE coupon_campaigns (
 id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT, template_id BIGINT UNSIGNED NOT NULL,
 mode ENUM('PUBLIC','FLASH','DIRECT') NOT NULL,
 state ENUM('DRAFT','ACTIVE','STOPPED','ENDED') NOT NULL DEFAULT 'DRAFT',
 total_count INT UNSIGNED NOT NULL, issued_count INT UNSIGNED NOT NULL DEFAULT 0,
 claim_from_ms BIGINT UNSIGNED NOT NULL, claim_until_ms BIGINT UNSIGNED NOT NULL,
 created_by BIGINT UNSIGNED NOT NULL, created_at_ms BIGINT UNSIGNED NOT NULL,
 FOREIGN KEY(template_id) REFERENCES coupon_templates(id), FOREIGN KEY(created_by) REFERENCES users(id),
 KEY coupon_campaign_window(state,claim_from_ms,claim_until_ms),
 CHECK(total_count>0 AND total_count<=100000000), CHECK(issued_count<=total_count),
 CHECK(claim_until_ms>claim_from_ms)
) ENGINE=InnoDB;
CREATE TABLE coupon_issue_batches (
 id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin PRIMARY KEY,
 campaign_id BIGINT UNSIGNED NOT NULL, actor_id BIGINT UNSIGNED NOT NULL,
 reason VARCHAR(300) NOT NULL, fingerprint CHAR(64) CHARACTER SET ascii NOT NULL,
 state ENUM('PROCESSING','COMPLETED','PARTIAL') NOT NULL DEFAULT 'PROCESSING',
 created_at_ms BIGINT UNSIGNED NOT NULL, updated_at_ms BIGINT UNSIGNED NOT NULL,
 FOREIGN KEY(campaign_id) REFERENCES coupon_campaigns(id), FOREIGN KEY(actor_id) REFERENCES users(id)
) ENGINE=InnoDB;
CREATE TABLE coupon_issue_targets (
 batch_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
 user_id BIGINT UNSIGNED NOT NULL, state ENUM('PENDING','SUCCEEDED','FAILED') NOT NULL DEFAULT 'PENDING',
 failure_code VARCHAR(80), updated_at_ms BIGINT UNSIGNED NOT NULL,
 PRIMARY KEY(batch_id,user_id), FOREIGN KEY(batch_id) REFERENCES coupon_issue_batches(id),
 FOREIGN KEY(user_id) REFERENCES users(id)
) ENGINE=InnoDB;
CREATE TABLE coupon_claims (
 request_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin PRIMARY KEY,
 campaign_id BIGINT UNSIGNED NOT NULL, user_id BIGINT UNSIGNED NOT NULL,
 reservation_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin,
 state ENUM('PROCESSING','SUCCEEDED','FAILED') NOT NULL,
 failure_code VARCHAR(80), compensation_state ENUM('NONE','PENDING','RELEASED') NOT NULL DEFAULT 'NONE',
 created_at_ms BIGINT UNSIGNED NOT NULL, updated_at_ms BIGINT UNSIGNED NOT NULL,
 UNIQUE KEY coupon_claim_user(campaign_id,user_id), UNIQUE KEY coupon_reservation(reservation_id),
 KEY coupon_pending(state,updated_at_ms),
 FOREIGN KEY(campaign_id) REFERENCES coupon_campaigns(id), FOREIGN KEY(user_id) REFERENCES users(id)
) ENGINE=InnoDB;
CREATE TABLE user_coupons (
 id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin PRIMARY KEY,
 campaign_id BIGINT UNSIGNED NOT NULL, user_id BIGINT UNSIGNED NOT NULL,
 claim_request_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
 state ENUM('AVAILABLE','LOCKED','USED','EXPIRED') NOT NULL DEFAULT 'AVAILABLE',
 locked_order_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin,
 order_kind ENUM('SHOP','SECKILL'), lock_version BIGINT UNSIGNED NOT NULL DEFAULT 0,
 locked_at_ms BIGINT UNSIGNED, used_at_ms BIGINT UNSIGNED,
 created_at_ms BIGINT UNSIGNED NOT NULL,
 UNIQUE KEY coupon_owner_campaign(user_id,campaign_id), UNIQUE KEY coupon_claim_once(claim_request_id),
 UNIQUE KEY coupon_order_binding(order_kind,locked_order_id), KEY coupon_wallet(user_id,state,created_at_ms,id),
 FOREIGN KEY(campaign_id) REFERENCES coupon_campaigns(id), FOREIGN KEY(user_id) REFERENCES users(id),
 FOREIGN KEY(claim_request_id) REFERENCES coupon_claims(request_id),
 CHECK((locked_order_id IS NULL AND order_kind IS NULL) OR (locked_order_id IS NOT NULL AND order_kind IS NOT NULL))
) ENGINE=InnoDB;
CREATE TABLE coupon_usages (
 id BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
 user_coupon_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
 order_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL, order_kind ENUM('SHOP','SECKILL') NOT NULL,
 lock_version BIGINT UNSIGNED NOT NULL,
 action ENUM('LOCK','USE','RELEASE') NOT NULL, created_at_ms BIGINT UNSIGNED NOT NULL,
 UNIQUE KEY coupon_usage_once(user_coupon_id,lock_version,action),
 KEY coupon_usage_order(order_kind,order_id), FOREIGN KEY(user_coupon_id) REFERENCES user_coupons(id)
) ENGINE=InnoDB;
-- 通知失败可重投，不重新发券；事务内登记通知事件。
CREATE TABLE coupon_outbox (
 id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin PRIMARY KEY,
 user_coupon_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
 kind VARCHAR(40) NOT NULL, state ENUM('PENDING','SENT') NOT NULL DEFAULT 'PENDING',
 created_at_ms BIGINT UNSIGNED NOT NULL, sent_at_ms BIGINT UNSIGNED,
 UNIQUE KEY coupon_notice_once(user_coupon_id,kind), KEY coupon_notice_pending(state,created_at_ms),
 FOREIGN KEY(user_coupon_id) REFERENCES user_coupons(id)
) ENGINE=InnoDB;
ALTER TABLE shop_orders
 ADD COLUMN goods_amount_fen BIGINT UNSIGNED NOT NULL DEFAULT 0,
 ADD COLUMN coupon_discount_fen BIGINT UNSIGNED NOT NULL DEFAULT 0,
 ADD COLUMN user_coupon_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin,
 ADD COLUMN coupon_rule_snapshot JSON;
UPDATE shop_orders SET goods_amount_fen=amount_fen;
ALTER TABLE shop_items
 ADD COLUMN coupon_discount_fen BIGINT UNSIGNED NOT NULL DEFAULT 0,
 ADD COLUMN paid_amount_fen BIGINT UNSIGNED NOT NULL DEFAULT 0;
UPDATE shop_items SET paid_amount_fen=price_fen*quantity;
ALTER TABLE orders
 ADD COLUMN goods_amount_fen BIGINT UNSIGNED NOT NULL DEFAULT 0,
 ADD COLUMN coupon_discount_fen BIGINT UNSIGNED NOT NULL DEFAULT 0,
 ADD COLUMN user_coupon_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin,
 ADD COLUMN coupon_rule_snapshot JSON;
UPDATE orders SET goods_amount_fen=amount_fen;
