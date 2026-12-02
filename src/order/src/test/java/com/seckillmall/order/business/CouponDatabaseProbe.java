package com.seckillmall.order.business;

import java.util.*;
import java.util.concurrent.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;

/** 独立MySQL测试库运行的真实事务探针；不是生产任务，不调用支付渠道。 */
public final class CouponDatabaseProbe {
  public static void main(String[] args)throws Exception{
    String database=System.getenv("COUPON_TEST_DATABASE");
    if(database==null||!database.matches("coupon_test_[a-f0-9]{16}"))throw new IllegalArgumentException("ISOLATED_DATABASE_REQUIRED");
    var ds=new DriverManagerDataSource("jdbc:mysql://seckill-mall-support-lab-mysql-1:3306/"+database+"?allowPublicKeyRetrieval=true&useSSL=false&characterEncoding=UTF-8","root",System.getenv("COUPON_TEST_PASSWORD"));
    var db=new JdbcTemplate(ds);var store=new Store(db,new TransactionTemplate(new DataSourceTransactionManager(ds)));
    long now=store.now();String run=UUID.randomUUID().toString();
    long template=store.insert("INSERT INTO coupon_templates(title,kind,threshold_fen,face_fen,scope_kind,valid_from_ms,valid_until_ms,created_by,created_at_ms) VALUES(?,'AMOUNT',0,100,'ALL',?,?,1,?)",run,now-1000,now+3600000,now);
    long campaign=store.insert("INSERT INTO coupon_campaigns(template_id,mode,state,total_count,claim_from_ms,claim_until_ms,created_by,created_at_ms) VALUES(?,'PUBLIC','ACTIVE',5,?,?,1,?)",template,now-1000,now+3600000,now);
    List<Long> users=new ArrayList<>();
    for(int i=0;i<40;i++)users.add(store.insert("INSERT INTO users(username,password_hash,created_at_ms) VALUES(?,'fixture-not-a-login-hash',?)","cp_"+UUID.randomUUID().toString().replace("-", ""),now));
    var issuer=new CouponIssuance(store);ExecutorService pool=Executors.newFixedThreadPool(8);
    int accepted=0,soldOut=0;
    try{
      List<Future<String>> futures=new ArrayList<>();
      for(long user:users)futures.add(pool.submit(()->{
        try{issuer.issue(user,campaign,UUID.randomUUID().toString(),CouponIssuance.Channel.PUBLIC);return "OK";}
        catch(Fault f){return f.code;}
      }));
      for(var future:futures){String result=future.get(60,TimeUnit.SECONDS);if("OK".equals(result))accepted++;else if("COUPON_SOLD_OUT".equals(result))soldOut++;else throw new AssertionError(result);}
    }finally{pool.shutdownNow();}
    check(accepted==5&&soldOut==35,"ISSUANCE_CAPACITY");
    check(db.queryForObject("SELECT issued_count FROM coupon_campaigns WHERE id=?",Integer.class,campaign)==5,"ISSUED_COUNTER");
    check(db.queryForObject("SELECT COUNT(*) FROM user_coupons WHERE campaign_id=?",Integer.class,campaign)==5,"WALLET_COUNT");
    new CouponNotifications(store).drain();new CouponNotifications(store).drain();
    check(db.queryForObject("SELECT COUNT(*) FROM coupon_notifications n JOIN user_coupons u ON u.id=n.user_coupon_id WHERE u.campaign_id=?",Integer.class,campaign)==5,"NOTIFICATIONS_ONCE");
    var issued=store.one("SELECT * FROM user_coupons WHERE campaign_id=? LIMIT 1",campaign);
    long owner=Store.number(issued,"user_id");String coupon=issued.get("id").toString();
    var repeated=issuer.issue(owner,campaign,issued.get("claim_request_id").toString(),CouponIssuance.Channel.PUBLIC);
    check(coupon.equals(repeated.get("userCouponId")),"CLAIM_REPLAY");
    String first=UUID.randomUUID().toString(),second=UUID.randomUUID().toString();var lifecycle=new CouponLifecycle(store);
    createOrder(store,first,owner,coupon);createOrder(store,second,owner,coupon);
    store.transaction(()->{lifecycle.lock(owner,coupon,"SHOP",first);return null;});
    try{store.transaction(()->{lifecycle.lock(owner,coupon,"SHOP",second);return null;});throw new AssertionError("DOUBLE_LOCK");}catch(Fault f){check(f.code.equals("COUPON_NOT_AVAILABLE"),"DOUBLE_LOCK_REASON");}
    store.transaction(()->{db.update("UPDATE shop_orders SET status='CLOSED' WHERE id=?",first);lifecycle.releaseForOrder("SHOP",first);return null;});
    store.transaction(()->{lifecycle.lock(owner,coupon,"SHOP",second);lifecycle.releaseForOrder("SHOP",first);return null;});
    check(second.equals(store.one("SELECT locked_order_id FROM user_coupons WHERE id=?",coupon).get("locked_order_id")),"LATE_CLOSE");
    store.transaction(()->{db.update("UPDATE shop_orders SET status='PAID' WHERE id=?",second);lifecycle.useForOrder("SHOP",second);lifecycle.useForOrder("SHOP",second);return null;});
    store.transaction(()->{db.update("UPDATE shop_orders SET status='REFUNDED' WHERE id=?",second);lifecycle.releaseForOrder("SHOP",second);return null;});
    check("USED".equals(store.one("SELECT state FROM user_coupons WHERE id=?",coupon).get("state")),"REFUND_PRESERVES_USED");
    check(db.queryForObject("SELECT COUNT(*) FROM coupon_usages WHERE user_coupon_id=? AND action='USE'",Integer.class,coupon)==1,"USE_ONCE");
    System.out.println("COUPON_DATABASE_PROBE="+new com.fasterxml.jackson.databind.ObjectMapper().writeValueAsString(Map.of("passed",true,"contenders",40,"issued",accepted,"soldOut",soldOut,"duplicateClaim",true,"doubleLockRejected",true,"lateCloseSafe",true,"refundPreservesUsed",true)));
  }
  private static void check(boolean value,String reason){if(!value)throw new AssertionError(reason);}
  private static void createOrder(Store s,String id,long user,String coupon){
    long now=s.now();s.db.update("INSERT INTO shop_orders(id,user_id,retry_key,fingerprint,recipient,phone,address,amount_fen,goods_amount_fen,coupon_discount_fen,user_coupon_id,status,created_at_ms,expires_at_ms) VALUES(?,?,?,'fixture','fixture','fixture','fixture',400,500,100,?,'PENDING_PAYMENT',?,?)",id,user,UUID.randomUUID().toString(),coupon,now,now+600000);
  }
}
