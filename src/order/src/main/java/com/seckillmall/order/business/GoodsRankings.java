package com.seckillmall.order.business;

import jakarta.annotation.PostConstruct;
import jakarta.annotation.PreDestroy;
import java.util.*;
import java.util.concurrent.*;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.web.bind.annotation.*;

/** 按款汇总普通与秒杀支付。独立调度，避免阻塞关单、消息派发和支付请求。 */
@RestController
@ConditionalOnProperty(name = "mall.business-enabled", havingValue = "true")
public class GoodsRankings {
  private static final long DAY = 86_400_000L;
  private final JdbcTemplate db;
  private final TransactionTemplate publication;
  private final boolean demo, jobs;
  private final ScheduledExecutorService worker = Executors.newSingleThreadScheduledExecutor(
      Thread.ofPlatform().daemon().name("goods-rankings").factory());

  public GoodsRankings(JdbcTemplate db, TransactionTemplate transactions,
      @Value("${mall.rankings.include-mock:false}") boolean demo,
      @Value("${mall.jobs-enabled}") boolean jobs) {
    this.db = db;
    this.demo = demo;
    this.jobs = jobs;
    // 单条聚合语句共享同一读视图。RC 避免 INSERT SELECT 对订单范围加共享锁。
    publication = new TransactionTemplate(transactions.getTransactionManager());
    publication.setIsolationLevel(TransactionDefinition.ISOLATION_READ_COMMITTED);
    publication.setTimeout(30);
  }

  @PostConstruct
  void start() {
    if (jobs) worker.scheduleWithFixedDelay(() -> {
      try {
        refresh(System.currentTimeMillis());
      } catch (RuntimeException failure) {
        LoggerFactory.getLogger(GoodsRankings.class).warn("Ranking refresh failed", failure);
      }
    }, 0, 60, TimeUnit.SECONDS);
  }

  @PreDestroy
  void stop() { worker.shutdownNow(); }

  /** 任何一步失败均回滚。退款中的记录保留，已确认的秒杀退款不依赖订单状态变化。 */
  void refresh(long now) {
    publication.executeWithoutResult(tx -> {
      long last = db.queryForObject(
          "SELECT as_of_ms FROM goods_sales_rank_meta WHERE window_days=7 FOR UPDATE", Long.class);
      if (now - last < 60_000) return;
      String provider = demo ? "MOCK" : "WECHAT";
      db.update("DELETE FROM goods_sales_rank WHERE window_days IN (7,30)");
      db.update("""
          INSERT INTO goods_sales_rank(window_days,goods_id,sold_units)
          SELECT w.days_count,s.goods_id,SUM(paid.units)
          FROM (
            SELECT i.sku_id,i.quantity units,o.paid_at_ms paid_ms
            FROM shop_orders o JOIN shop_items i ON i.order_id=o.id
            WHERE o.provider IN ('WECHAT',?) AND o.status IN ('PAID','SHIPPED','DELIVERED')
              AND o.paid_at_ms>=? AND o.paid_at_ms<?
            UNION ALL
            SELECT o.sku_id,o.quantity,p.created_at_ms
            FROM payments p JOIN orders o ON o.id=p.order_id
            WHERE p.provider IN ('WECHAT',?) AND p.status='SUCCEEDED' AND o.status='PAID'
              AND p.created_at_ms>=? AND p.created_at_ms<?
              AND NOT EXISTS (SELECT 1 FROM mock_refunds r WHERE r.payment_id=p.id)
              AND NOT EXISTS (SELECT 1 FROM wx_payments x WHERE x.order_kind='SECKILL'
                              AND x.order_id=o.id AND x.state='REFUNDED')
          ) paid JOIN skus s ON s.id=paid.sku_id
          JOIN (SELECT 7 days_count UNION ALL SELECT 30) w
            ON w.days_count=30 OR paid.paid_ms>=?
          GROUP BY w.days_count,s.goods_id
          """, provider, now-30*DAY, now, provider, now-30*DAY, now, now-7*DAY);
      db.update("UPDATE goods_sales_rank_meta SET as_of_ms=?,demo=? WHERE window_days IN (7,30)",
          now, demo);
    });
  }

  /** 先取榜单前 N 项，再核对普通库存。尺码仅用于推荐，不影响整款销量和名次。 */
  @GetMapping("/api/goods/rankings")
  public Map<String,Object> rankings(@RequestParam(defaultValue="7d") String window,
      @RequestParam(defaultValue="10") String limit) {
    if (!Set.of("7d","30d").contains(window) || !limit.matches("[1-9]|[1-4][0-9]|50"))
      throw new Fault(400, "INVALID_RANKING_QUERY");
    int days = window.equals("7d") ? 7 : 30;
    return db.query("""
        SELECT m.as_of_ms,t.*,
          (SELECT GROUP_CONCAT(DISTINCT s.size_eu ORDER BY s.size_eu)
           FROM skus s WHERE s.goods_id=t.goods_id AND s.unallocated_stock>0) sizes
        FROM goods_sales_rank_meta m LEFT JOIN (
          SELECT r.goods_id,r.sold_units,g.title,g.image_url
          FROM goods_sales_rank r JOIN goods g ON g.id=r.goods_id
          WHERE r.window_days=? AND g.enabled=1 AND r.sold_units>0
          ORDER BY r.sold_units DESC,r.goods_id LIMIT ?
        ) t ON TRUE
        WHERE m.window_days=? AND m.demo=?
        ORDER BY t.sold_units DESC,t.goods_id
        """, rs -> {
      if (!rs.next() || rs.getLong("as_of_ms")==0) throw new Fault(503,"RANKING_NOT_READY");
      long asOf = rs.getLong("as_of_ms");
      if (System.currentTimeMillis()-asOf > 300_000) throw new Fault(503,"RANKING_STALE");
      List<Map<String,Object>> items = new ArrayList<>();
      do {
        if (rs.getString("goods_id")==null) break;
        String sizes = rs.getString("sizes");
        items.add(Map.of("rank", items.size()+1, "goodsId", rs.getString("goods_id"),
            "title", rs.getString("title"), "imageUrl", Objects.toString(rs.getString("image_url"), ""),
            "soldUnits", rs.getString("sold_units"), "inStock", sizes!=null,
            "availableSizes", sizes==null || sizes.isBlank() ? List.of() : List.of(sizes.split(","))));
      } while (rs.next());
      return Map.of("window",window,"asOfMs",Long.toString(asOf),"demo",demo,"items",items);
    }, days, Integer.parseInt(limit), days, demo);
  }
}
