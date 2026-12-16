package com.seckillmall.order.business;

import static org.junit.jupiter.api.Assertions.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.transaction.support.TransactionTemplate;

/** 由 scripts/test-rankings.sh 创建空库，使用真实迁移验证 SQL、事务及 HTTP 序列化。 */
class GoodsRankingsIT {
  @Test void publishedSnapshot() throws Exception {
    int port = Integer.parseInt(System.getenv("RANK_IT_PORT"));
    var source = new DriverManagerDataSource(
        "jdbc:mysql://127.0.0.1:" + port + "/rankcheck", "root", "");
    var db = new JdbcTemplate(source);
    var tx = new TransactionTemplate(new DataSourceTransactionManager(source));
    var api = new GoodsRankings(db, tx, false, false);
    var mvc = MockMvcBuilders.standaloneSetup(api).setControllerAdvice(new Errors()).build();
    String path = "/api/goods/rankings";
    long now = System.currentTimeMillis(), day = 86400000L;
    mvc.perform(get(path)).andExpect(status().isServiceUnavailable());
    mvc.perform(get(path).param("limit","51")).andExpect(status().isBadRequest());
    mvc.perform(get(path).param("window","1d")).andExpect(status().isBadRequest());
    api.refresh(now-120000);
    mvc.perform(get(path)).andExpect(jsonPath("$.items").isEmpty());
    db.update("INSERT INTO users(id,username,password_hash,created_at_ms) VALUES(1,'a','x',1)");
    db.update("INSERT INTO goods(id,title,description) VALUES(1,'A',''),(2,'B','')");
    db.update("INSERT INTO skus(id,goods_id,price_fen,unallocated_stock,size_eu) VALUES"
        + "(1,1,100,5,'42'),(2,1,100,0,'43'),(3,2,100,0,'42')");
    for (String id : new String[]{"new","old","mock","future","expired","returned"}) {
      long at = switch(id) {
        case "new" -> now-7*day;
        case "old" -> now-30*day;
        case "future" -> now;
        case "expired" -> now-30*day-1;
        default -> now-500;
      };
      db.update("""
          INSERT INTO shop_orders(id,user_id,retry_key,fingerprint,recipient,phone,address,
            amount_fen,status,created_at_ms,expires_at_ms,paid_at_ms,provider)
          VALUES(?,1,?,'x','x','x','x',100,?,1,2,?,?)
          """, id,id,id.equals("returned")?"REFUNDED":"DELIVERED",at,id.equals("mock")?"MOCK":"WECHAT");
      db.update("INSERT INTO shop_items(order_id,sku_id,title,size_eu,image_url,quantity,price_fen)"
          + " VALUES(?,3,'B','42','',4,100)",id);
    }
    db.update("INSERT INTO shop_items(order_id,sku_id,title,size_eu,image_url,quantity,price_fen)"
        + " VALUES('new',1,'A','42','',2,100),('new',2,'A','43','',1,100)");
    db.update("INSERT INTO activities(id,name,starts_at_ms,ends_at_ms) VALUES(1,'test',1,2)");
    db.update("INSERT INTO activity_stock(activity_id,sku_id,initial_stock,available_stock,price_fen) VALUES(1,1,2,1,100)");
    db.update("INSERT INTO seckill_requests(reservation_id,request_id,activity_id,sku_id,user_id,epoch,price_fen,status,created_at_ms)"
        + " VALUES('r','req',1,1,1,1,100,'ORDER_CREATED',1)");
    db.update("INSERT INTO orders(id,reservation_id,activity_id,sku_id,user_id,amount_fen,status,created_at_ms,expires_at_ms)"
        + " VALUES('o','r',1,1,1,100,'PAID',1,2)");
    db.update("INSERT INTO payments VALUES('p','o','k',100,'SUCCEEDED','WECHAT','t',?)",now-500);
    db.update("INSERT INTO wx_payments(id,order_kind,order_id,user_id,amount_fen,mchid,appid,out_trade_no,state,expires_at_ms,created_at_ms)"
        + " VALUES('wx','SECKILL','o',1,100,'m','a','n','REFUNDING',2,1)");
    api.refresh(now);
    api.refresh(now+1);
    mvc.perform(get(path)).andExpect(status().isOk()).andExpect(jsonPath("$.items.length()").value(2))
        .andExpect(jsonPath("$.items[0].goodsId").value("1")).andExpect(jsonPath("$.items[0].soldUnits").value("4"))
        .andExpect(jsonPath("$.items[0].availableSizes[0]").value("42"))
        .andExpect(jsonPath("$.items[1].inStock").value(false)).andExpect(jsonPath("$.asOfMs").value(""+now));
    mvc.perform(get(path).param("window","30d").param("limit","1"))
        .andExpect(jsonPath("$.items.length()").value(1)).andExpect(jsonPath("$.items[0].soldUnits").value("8"));
    db.update("UPDATE wx_payments SET state='REFUNDED'");
    db.update("UPDATE shop_orders SET paid_at_ms=? WHERE id='future'",now+day);
    api.refresh(now+60000);
    mvc.perform(get(path)).andExpect(jsonPath("$.items").isEmpty());
    var demo = new GoodsRankings(db,tx,true,false);
    demo.refresh(now+120000);
    mvc.perform(get(path)).andExpect(status().isServiceUnavailable());
    assertEquals(true,demo.rankings("7d","10").get("demo"));
    db.update("UPDATE payments SET provider='MOCK'");
    db.update("DELETE FROM wx_payments WHERE order_id='o'");
    demo.refresh(now+180000);
    assertEquals(2,db.queryForObject("SELECT COUNT(*) FROM goods_sales_rank WHERE window_days=7",Integer.class));
    db.update("INSERT INTO mock_refunds VALUES('m','p','k',100,1)");
    demo.refresh(now+240000);
    assertEquals(1,db.queryForObject("SELECT COUNT(*) FROM goods_sales_rank WHERE window_days=7",Integer.class));
    db.update("UPDATE goods SET enabled=0 WHERE id=2");
    assertEquals(java.util.List.of(),demo.rankings("7d","10").get("items"));
    // 发布中途失败必须完整保留旧快照。
    db.execute("CREATE TRIGGER fail_publish BEFORE UPDATE ON goods_sales_rank_meta FOR EACH ROW SIGNAL SQLSTATE '45000'");
    assertThrows(org.springframework.dao.DataAccessException.class,()->demo.refresh(now+300000));
    assertEquals(now+240000,db.queryForObject("SELECT MIN(as_of_ms) FROM goods_sales_rank_meta",Long.class));
    assertEquals(1,db.queryForObject("SELECT COUNT(*) FROM goods_sales_rank WHERE window_days=7",Integer.class));
    db.execute("DROP TRIGGER fail_publish");
    db.update("UPDATE goods_sales_rank_meta SET as_of_ms=1");
    assertEquals("RANKING_STALE",assertThrows(Fault.class,()->demo.rankings("7d","10")).code);
  }
}
