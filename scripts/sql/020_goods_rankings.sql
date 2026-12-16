-- 榜单仅保存可重建的销量。锁定 7 天元数据行串行化发布，不锁商品行做计数。
CREATE TABLE goods_sales_rank_meta (
  window_days SMALLINT UNSIGNED PRIMARY KEY,
  as_of_ms BIGINT UNSIGNED NOT NULL DEFAULT 0,
  demo BOOLEAN NOT NULL DEFAULT FALSE
) ENGINE=InnoDB;
INSERT INTO goods_sales_rank_meta(window_days) VALUES (7),(30);

CREATE TABLE goods_sales_rank (
  window_days SMALLINT UNSIGNED NOT NULL,
  goods_id BIGINT UNSIGNED NOT NULL,
  sold_units BIGINT UNSIGNED NOT NULL,
  PRIMARY KEY(window_days,goods_id),
  KEY ix_goods_sales_top(window_days,sold_units DESC,goods_id),
  FOREIGN KEY(goods_id) REFERENCES goods(id)
) ENGINE=InnoDB;

CREATE INDEX ix_shop_rank_paid ON shop_orders(provider,paid_at_ms);
CREATE INDEX ix_flash_rank_paid ON payments(provider,created_at_ms);
