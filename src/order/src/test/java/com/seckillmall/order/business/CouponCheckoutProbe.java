package com.seckillmall.order.business;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.JsonNode;
import java.util.*;
import org.springframework.data.redis.connection.lettuce.LettuceConnectionFactory;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.*;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.transaction.support.TransactionTemplate;

/** 实际身份/Redis/MySQL与Servlet控制器闭环；不出网调用支付渠道。 */
public final class CouponCheckoutProbe {
  private static final ObjectMapper JSON=new ObjectMapper();
  private static JsonNode json(Object value){return JSON.valueToTree(value);}
  private static void check(boolean value,String reason){if(!value)throw new AssertionError(reason);}
  @SuppressWarnings("unchecked") private static Map<String,Object> map(Object value){return (Map<String,Object>)value;}
  public static void main(String[] args)throws Exception{
    String database=System.getenv("COUPON_TEST_DATABASE");if(database==null||!database.matches("coupon_test_[a-f0-9]{16}"))throw new IllegalArgumentException("ISOLATED_DATABASE_REQUIRED");
    var ds=new DriverManagerDataSource("jdbc:mysql://seckill-mall-support-lab-mysql-1:3306/"+database+"?allowPublicKeyRetrieval=true&useSSL=false","root",System.getenv("COUPON_TEST_PASSWORD"));
    var store=new Store(new JdbcTemplate(ds),new TransactionTemplate(new DataSourceTransactionManager(ds)));
    var factory=new LettuceConnectionFactory("seckill-mall-support-lab-redis-1",6379);factory.afterPropertiesSet();factory.start();
    try{
      var redis=new StringRedisTemplate(factory);String prefix="couponprobe_"+UUID.randomUUID().toString().replace("-","");
      var cache=new Cache(redis,JSON,prefix,"/app/lua");var sessions=new Sessions(store,cache,new AdminMfa(store,""));
      String name="cc_"+UUID.randomUUID().toString().replace("-", ""),password=UUID.randomUUID().toString();
      JsonNode credentials=json(Map.of("username",name,"password",password));
      sessions.register(credentials,"isolated-probe");var login=sessions.login(credentials,"isolated-probe");
      long owner=Long.parseLong(login.get("userId").toString());
      var request=new MockHttpServletRequest();request.addHeader("Authorization","Bearer "+login.get("token"));
      long now=store.now();
      long goods=store.insert("INSERT INTO goods(title,description,enabled) VALUES('coupon fixture','fixture',1)");
      long sku=store.insert("INSERT INTO skus(goods_id,price_fen,unallocated_stock,version) VALUES(?,79900,10,0)",goods);
      long template=store.insert("INSERT INTO coupon_templates(title,kind,threshold_fen,face_fen,scope_kind,valid_from_ms,valid_until_ms,created_by,created_at_ms) VALUES('checkout fixture','THRESHOLD',50000,5000,'ALL',?,?,1,?)",now-1000,now+3600000,now);
      long campaign=store.insert("INSERT INTO coupon_campaigns(template_id,mode,state,total_count,claim_from_ms,claim_until_ms,created_by,created_at_ms) VALUES(?,'PUBLIC','ACTIVE',1,?,?,1,?)",template,now-1000,now+3600000,now);
      var api=new CouponApi(store,sessions);String claim=UUID.randomUUID().toString();
      String coupon=map(api.claim(Long.toString(campaign),json(Map.of("requestId",claim)),request)).get("userCouponId").toString();
      check(!((List<?>)map(api.wallet(request,20,"","AVAILABLE")).get("items")).isEmpty(),"WALLET_AVAILABLE");
      JsonNode otherCredentials=json(Map.of("username","foreign_"+UUID.randomUUID().toString().replace("-",""),"password",UUID.randomUUID().toString()));
      sessions.register(otherCredentials,"isolated-probe");var otherLogin=sessions.login(otherCredentials,"isolated-probe");
      var foreignRequest=new MockHttpServletRequest();foreignRequest.addHeader("Authorization","Bearer "+otherLogin.get("token"));
      check(((List<?>)map(api.wallet(foreignRequest,20,"","ALL")).get("items")).isEmpty(),"FOREIGN_WALLET_ISOLATED");
      try{api.claimResult(claim,foreignRequest);throw new AssertionError("FOREIGN_CLAIM_VISIBLE");}
      catch(Fault f){check(f.status==404,"FOREIGN_CLAIM_HIDDEN");}
      try{new CouponAdminApi(store,sessions).templates(20,null,foreignRequest);throw new AssertionError("USER_READ_ADMIN_RULES");}
      catch(Fault f){check(f.status==403,"ADMIN_COUPON_PERMISSION");}
      var retail=new Retail(store,sessions,900000);String address=map(retail.address(json(Map.of("recipient","Fixture","phone","123456789","address","fixture address")),request)).get("id").toString();
      var items=List.of(Map.of("skuId",Long.toString(sku),"quantity","1"));
      check(!((List<?>)map(retail.couponOptions(json(Map.of("items",items)),request)).get("items")).isEmpty(),"COUPON_OPTIONS");
      var quote=map(retail.quote(json(Map.of("items",items,"userCouponId",coupon)),request));check("74900".equals(quote.get("payableAmountFen")),"QUOTE_AMOUNT");
      Map<String,Object> checkout=new LinkedHashMap<>(Map.of("items",items,"addressId",address,"idempotencyKey",UUID.randomUUID().toString(),"userCouponId",coupon,"quoteHash",quote.get("quoteHash")));
      var first=map(retail.checkout(json(checkout),request));String order=first.get("id").toString();check("74900".equals(first.get("amount_fen")),"ORDER_AMOUNT");
      check(order.equals(map(retail.checkout(json(checkout),request)).get("id")),"CHECKOUT_REPLAY");
      retail.action(order,"cancel",json(Map.of("idempotencyKey",UUID.randomUUID().toString())),request);
      checkout.put("idempotencyKey",UUID.randomUUID().toString());var second=map(retail.checkout(json(checkout),request));String next=second.get("id").toString();
      retail.action(next,"pay",json(Map.of("idempotencyKey",UUID.randomUUID().toString())),request);
      retail.action(next,"refund",json(Map.of("idempotencyKey",UUID.randomUUID().toString())),request);
      check("USED".equals(store.one("SELECT state FROM user_coupons WHERE id=?",coupon).get("state")),"REFUND_NO_COUPON_RETURN");
      check(store.db.queryForObject("SELECT unallocated_stock FROM skus WHERE id=?",Integer.class,sku)==10,"STOCK_RESTORED");
      // 同时放行支付和取消，核对最终订单、券、库存与幂等事件共同收敛。
      int paidWins=0,closedWins=0;
      var pool=java.util.concurrent.Executors.newFixedThreadPool(2);
      try{for(int round=0;round<24;round++){
        long raceCampaign=store.insert("INSERT INTO coupon_campaigns(template_id,mode,state,total_count,claim_from_ms,claim_until_ms,created_by,created_at_ms) VALUES(?,'PUBLIC','ACTIVE',1,?,?,1,?)",template,now-1000,now+3600000,now);
        String raceCoupon=map(api.claim(Long.toString(raceCampaign),json(Map.of("requestId",UUID.randomUUID().toString())),request)).get("userCouponId").toString();
        var raceQuote=map(retail.quote(json(Map.of("items",items,"userCouponId",raceCoupon)),request));
        String raceOrder=map(retail.checkout(json(Map.of("items",items,"addressId",address,"idempotencyKey",UUID.randomUUID().toString(),"userCouponId",raceCoupon,"quoteHash",raceQuote.get("quoteHash"))),request)).get("id").toString();
        var gate=new java.util.concurrent.CountDownLatch(1);
        var tasks=new ArrayList<java.util.concurrent.Future<?>>();
        for(String action:List.of("pay","cancel"))tasks.add(pool.submit(()->{
          try{gate.await();retail.action(raceOrder,action,json(Map.of("idempotencyKey",UUID.randomUUID().toString())),request);}
          catch(Fault f){check(f.status==409,"UNEXPECTED_RACE_FAULT");}
          catch(InterruptedException e){Thread.currentThread().interrupt();throw new RuntimeException(e);}
        }));
        gate.countDown();for(var task:tasks)task.get(30,java.util.concurrent.TimeUnit.SECONDS);
        String state=store.one("SELECT status FROM shop_orders WHERE id=?",raceOrder).get("status").toString();
        boolean paid=state.equals("PAID");check(paid||state.equals("CLOSED"),"RACE_NOT_TERMINAL");
        check((paid?"USED":"AVAILABLE").equals(store.one("SELECT state FROM user_coupons WHERE id=?",raceCoupon).get("state")),"RACE_COUPON_STATE");
        check(store.db.queryForObject("SELECT unallocated_stock FROM skus WHERE id=?",Integer.class,sku)==(paid?9:10),"RACE_STOCK");
        String winner=paid?"pay":"cancel";
        retail.action(raceOrder,winner,json(Map.of("idempotencyKey",UUID.randomUUID().toString())),request);
        check(store.db.queryForObject("SELECT COUNT(*) FROM coupon_usages WHERE user_coupon_id=?",Integer.class,raceCoupon)==2,"RACE_DUPLICATE_EVENT");
        if(paid){paidWins++;retail.action(raceOrder,"refund",json(Map.of("idempotencyKey",UUID.randomUUID().toString())),request);}else closedWins++;
        check(store.db.queryForObject("SELECT unallocated_stock FROM skus WHERE id=?",Integer.class,sku)==10,"RACE_FINAL_STOCK");
      }}finally{pool.shutdownNow();}
      System.out.println("COUPON_PAYMENT_RACE="+JSON.writeValueAsString(Map.of("rounds",24,"paidWins",paidWins,"closedWins",closedWins,"passed",true)));
      long flash=store.insert("INSERT INTO coupon_campaigns(template_id,mode,total_count,claim_from_ms,claim_until_ms,created_by,created_at_ms) VALUES(?,'FLASH',1,?,?,1,?)",template,now-1000,now+3600000,now);
      var manager=new CouponFlashCampaigns(store,cache,"/app/lua");var published=manager.publish(flash);
      String ledger=prefix+":coupon:{"+flash+"}:ledger",epoch=published.get("epoch").toString();
      String lua=java.nio.file.Files.readString(java.nio.file.Path.of("/app/lua/coupon_claim.lua"));
      var reserved=cache.eval(lua,ledger,Long.toString(owner),UUID.randomUUID().toString(),UUID.randomUUID().toString(),epoch,"100");
      check("ACCEPTED".equals(reserved.get(0)),"FLASH_RESERVATION");manager.publish(flash);
      check("0".equals(redis.opsForHash().get(ledger,"remaining")),"REPUBLICATION_PRESERVES_STOCK");
      String reservation=cache.json(reserved.get(1)).get("reservationId").asText();
      var event=CouponReservedEvent.parse(cache.json(redis.opsForHash().get(ledger,"pending:"+reservation).toString()));
      var consumer=new CouponFlashConsumer(store,cache);
      var forged=new CouponReservedEvent(event.eventId(),UUID.randomUUID().toString(),event.reservationId(),event.userId(),event.campaignId(),event.ruleVersion(),event.epoch(),event.createdAtMs());
      try{consumer.accept(forged);throw new AssertionError("FORGED_COUPON_EVENT");}catch(Fault fault){check("COUPON_ORIGIN_MISMATCH".equals(fault.code),"FORGED_EVENT_REASON");}
      var delivered=consumer.accept(event);
      check("SUCCEEDED".equals(delivered.get("state")),"FLASH_ISSUED");
      check(delivered.get("user_coupon_id").equals(consumer.accept(event).get("user_coupon_id")),"FLASH_DUPLICATE_EVENT");
      var mirror=new CouponFlashMirror(store,cache);mirror.drain();mirror.drain();
      check("0".equals(redis.opsForHash().get(ledger,"pendingCount")),"FLASH_PENDING_CLEARED");
      check("0".equals(redis.opsForHash().get(ledger,"remaining")),"FLASH_SUCCESS_NO_RESTOCK");
      manager.stop(flash);
      check("CAMPAIGN_NOT_ACTIVE".equals(cache.eval(lua,ledger,"999",UUID.randomUUID().toString(),UUID.randomUUID().toString(),epoch,"100").get(0)),"FLASH_STOP");
      long missing=store.insert("INSERT INTO coupon_campaigns(template_id,mode,total_count,claim_from_ms,claim_until_ms,created_by,created_at_ms) VALUES(?,'FLASH',1,?,?,1,?)",template,now-1000,now+3600000,now);
      manager.publish(missing);redis.delete(prefix+":coupon:{"+missing+"}:ledger");
      try{manager.publish(missing);throw new AssertionError("MISSING_LEDGER_RESET");}catch(Fault f){check("LEDGER_RECOVERY_REQUIRED".equals(f.code),"MISSING_LEDGER_REASON");}
      long failing=store.insert("INSERT INTO coupon_campaigns(template_id,mode,total_count,claim_from_ms,claim_until_ms,created_by,created_at_ms) VALUES(?,'FLASH',1,?,?,1,?)",template,now-1000,now+3600000,now);
      var failurePublished=manager.publish(failing);String failingLedger=prefix+":coupon:{"+failing+"}:ledger";
      var failureReserved=cache.eval(lua,failingLedger,Long.toString(owner),UUID.randomUUID().toString(),UUID.randomUUID().toString(),failurePublished.get("epoch").toString(),"100");
      String failedReservation=cache.json(failureReserved.get(1)).get("reservationId").asText();
      var failedEvent=CouponReservedEvent.parse(cache.json(redis.opsForHash().get(failingLedger,"pending:"+failedReservation).toString()));
      store.db.update("UPDATE users SET enabled=0 WHERE id=?",owner);
      check("FAILED".equals(consumer.accept(failedEvent).get("state")),"FLASH_FAILURE_FENCE");
      store.db.update("UPDATE users SET enabled=1 WHERE id=?",owner);
      check("FAILED".equals(consumer.accept(failedEvent).get("state")),"FLASH_FAILURE_IMMUTABLE");
      mirror.drain();mirror.drain();check("1".equals(redis.opsForHash().get(failingLedger,"remaining")),"FLASH_RESTOCK_ONCE");
      long directCampaign=store.insert("INSERT INTO coupon_campaigns(template_id,mode,state,total_count,claim_from_ms,claim_until_ms,created_by,created_at_ms) VALUES(?,'DIRECT','ACTIVE',2,?,?,1,?)",template,now-1000,now+3600000,now);
      var batches=new CouponBatches(store);String batchId=UUID.randomUUID().toString();
      batches.create(1,batchId,directCampaign,"fixture batch",List.of(owner,owner,1L));
      batches.create(1,batchId,directCampaign,"fixture batch",List.of(1L,owner));batches.process(batchId);
      check(store.db.queryForObject("SELECT COUNT(*) FROM user_coupons WHERE campaign_id=?",Integer.class,directCampaign)==2,"BATCH_REPLAY_NO_DUPLICATION");
      check(store.db.queryForObject("SELECT issued_count FROM coupon_campaigns WHERE id=?",Integer.class,directCampaign)==2,"BATCH_SHARED_QUOTA");
      check("COMPLETED".equals(store.one("SELECT state FROM coupon_issue_batches WHERE id=?",batchId).get("state")),"BATCH_COMPLETED");
      try{batches.create(1,batchId,directCampaign,"changed reason",List.of(owner,1L));throw new AssertionError("BATCH_CONTENT_CHANGED");}
      catch(Fault f){check("IDEMPOTENCY_CONFLICT".equals(f.code),"BATCH_CONFLICT_REASON");}
      CouponRecommendationProbe.run(store);
      CouponSeckillProbe.run(store,cache,sessions,request,owner,sku,address);
      System.out.println("COUPON_DATABASE_PROBE="+JSON.writeValueAsString(Map.of("passed",true,"realIdentity",true,"walletAndOptions",true,"quotedAndPaidFen",74900,"checkoutReplay",true,"cancelReusesCoupon",true,"refundPreservesUsed",true,"stockRestored",true,"flashChecks",Map.of("realSessionIsolation",true,"globalRecommendation",true,"batchIdempotency",true,"seckillTransactions",true,"originValidation",true,"consumeReplay",true,"terminalFailure",true,"restockOnce",true),"scope","real dependencies and Servlet controllers; MOCK payment; no public HTTP/MQ transport")));
    }finally{factory.destroy();}
  }
}
