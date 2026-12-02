package com.seckillmall.order.business;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.*;
import org.springframework.mock.web.MockHttpServletRequest;

/** 真实SQL/Redis事务探针；种入原预占事实，不代替C++入口或MQ验收。 */
final class CouponSeckillProbe {
  private static final ObjectMapper JSON=new ObjectMapper();
  private static void check(boolean value,String label){if(!value)throw new AssertionError(label);}
  static void run(Store store,Cache cache,Sessions sessions,MockHttpServletRequest request,long owner,long sku,String address)throws Exception{
    long now=store.now();var checkout=new SeckillCheckout(store,cache,sessions);var orders=new Orders(store,cache,900000);
    for(String scenario:List.of("cancel","pay","unavailable")){
      long template=store.insert("INSERT INTO coupon_templates(title,kind,threshold_fen,face_fen,scope_kind,allow_seckill,valid_from_ms,valid_until_ms,created_by,created_at_ms) VALUES('seckill fixture','AMOUNT',0,1000,'ALL',1,?,?,1,?)",now-1000,now+3600000,now);
      long campaign=store.insert("INSERT INTO coupon_campaigns(template_id,mode,state,total_count,claim_from_ms,claim_until_ms,created_by,created_at_ms) VALUES(?,'PUBLIC','ACTIVE',1,?,?,1,?)",template,now-1000,now+3600000,now);
      String coupon=new CouponIssuance(store).issue(owner,campaign,UUID.randomUUID().toString(),CouponIssuance.Channel.PUBLIC).get("userCouponId").toString();
      long activity=store.insert("INSERT INTO activities(name,starts_at_ms,ends_at_ms,status) VALUES('coupon fixture',?,?,'ACTIVE')",now-1000,now+3600000);
      store.db.update("INSERT INTO activity_stock(activity_id,sku_id,initial_stock,available_stock,price_fen) VALUES(?,?,1,1,10000)",activity,sku);
      var quote=SeckillCoupon.quote(store,owner,activity,sku,coupon);
      check(quote.amounts().payableAmountFen()==9000,"SECKILL_ACTIVITY_PRICE");
      String req=UUID.randomUUID().toString(),res=UUID.randomUUID().toString();
      var body=JSON.valueToTree(Map.of("activityId",Long.toString(activity),"skuId",Long.toString(sku),"addressId",address,"requestId",req,"userCouponId",coupon,"quoteHash",quote.quoteHash()));
      checkout.prepare(body,request);checkout.prepare(body,request);
      var event=new ReservedEvent(res,req,owner,activity,sku,1,10000,store.now(),"coupon-probe");
      cache.redis.opsForHash().putAll(cache.ledger(activity,sku),Map.of("epoch","1","priceFen","10000","user:"+owner,res,"req:"+owner+":"+req,JSON.writeValueAsString(Map.of("reservationId",res,"createdAtMs",Long.toString(event.createdAtMs()),"state","QUEUED","released",false))));
      if(scenario.equals("unavailable"))store.db.update("UPDATE user_coupons SET state='EXPIRED' WHERE id=?",coupon);
      orders.accept(event);orders.accept(event);
      var order=store.one("SELECT * FROM orders WHERE reservation_id=?",res);
      if(scenario.equals("unavailable")){
        check(order==null,"NO_FULL_PRICE_FALLBACK");
        check("COMPENSATING".equals(store.one("SELECT status FROM seckill_requests WHERE reservation_id=?",res).get("status")),"COUPON_FAILURE_COMPENSATES");
        check(store.db.queryForObject("SELECT available_stock FROM activity_stock WHERE activity_id=? AND sku_id=?",Integer.class,activity,sku)==1,"FAILED_ORDER_STOCK_ROLLED_BACK");continue;
      }
      check(Store.number(order,"amount_fen")==9000&&Store.number(order,"goods_amount_fen")==10000&&Store.number(order,"coupon_discount_fen")==1000,"SECKILL_FROZEN_AMOUNTS");
      check("LOCKED".equals(store.one("SELECT state FROM user_coupons WHERE id=?",coupon).get("state")),"SECKILL_LOCKED");
      String id=order.get("id").toString();
      if(scenario.equals("cancel")){
        orders.cancel(owner,id);orders.cancel(owner,id);
        check("AVAILABLE".equals(store.one("SELECT state FROM user_coupons WHERE id=?",coupon).get("state")),"SECKILL_CANCEL_RELEASE");
      }else{
        var payment=JSON.valueToTree(Map.of("orderId",id,"idempotencyKey",UUID.randomUUID().toString()));
        orders.pay(owner,payment);orders.pay(owner,payment);orders.refund(owner,payment);
        check("USED".equals(store.one("SELECT state FROM user_coupons WHERE id=?",coupon).get("state")),"SECKILL_REFUND_PRESERVES_USED");
        check(store.db.queryForObject("SELECT amount_fen FROM mock_refunds WHERE payment_id=(SELECT id FROM payments WHERE order_id=?)",Long.class,id)==9000,"SECKILL_REFUND_PAYABLE_ONLY");
      }
    }
  }
}
