-- 前置选券与报价绑定原请求；旧请求无券兼容，异步消费者重新验证并锁券。
ALTER TABLE seckill_checkouts
 ADD COLUMN user_coupon_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin NULL,
 ADD COLUMN coupon_quote_hash CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NULL,
 ADD CONSTRAINT fk_seckill_checkout_coupon FOREIGN KEY(user_coupon_id) REFERENCES user_coupons(id),
 ADD CONSTRAINT ck_seckill_checkout_coupon_pair CHECK
 ((user_coupon_id IS NULL AND coupon_quote_hash IS NULL) OR
  (user_coupon_id IS NOT NULL AND coupon_quote_hash IS NOT NULL));
