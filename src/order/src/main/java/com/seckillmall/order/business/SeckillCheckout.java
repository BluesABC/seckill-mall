package com.seckillmall.order.business;

import com.fasterxml.jackson.databind.JsonNode;
import jakarta.servlet.http.HttpServletRequest;
import java.time.Duration;
import java.util.Map;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.web.bind.annotation.*;

/** 秒杀收货信息前置：先提交不可变SQL快照，再发无个人信息的Redis入场标记。 */
@RestController
@ConditionalOnProperty(name="mall.business-enabled",havingValue="true")
public class SeckillCheckout {
  private final Store store; private final Cache cache; private final Sessions sessions;
  public SeckillCheckout(Store store,Cache cache,Sessions sessions){this.store=store;this.cache=cache;this.sessions=sessions;}

  /** 返回本人券对当前活动价的适用结果，包含默认禁用秒杀等不可用原因。 */
  @PostMapping("/api/shop/seckill/coupons")
  public Object coupons(@RequestBody JsonNode b,HttpServletRequest r){
    long user=sessions.auth(r.getHeader("Authorization")).userId();
    if(b.has("before"))Input.fields(b,"activityId","skuId","before");
    else Input.fields(b,"activityId","skuId");
    long activity=Input.id(b,"activityId"),sku=Input.id(b,"skuId");
    String before=b.has("before")?Input.text(b,"before",0,36):"";
    return new CouponQuote(store).options(user,"SECKILL",java.util.List.of(SeckillCoupon.line(store,activity,sku)),Map.of(sku,1L),before);
  }

  /** 仅试算，不预占库存或锁券；activityId/skuId及券均由后端核对。 */
  @PostMapping("/api/shop/seckill/quote")
  public Object quote(@RequestBody JsonNode b,HttpServletRequest r){
    long user=sessions.auth(r.getHeader("Authorization")).userId();
    Input.fields(b,"activityId","skuId","userCouponId");
    String coupon=Input.text(b,"userCouponId",0,36);if(!coupon.isEmpty())Input.uuid(coupon);
    var q=SeckillCoupon.quote(store,user,Input.id(b,"activityId"),Input.id(b,"skuId"),coupon);
    return Map.of("goodsAmountFen",Long.toString(q.amounts().goodsAmountFen()),"discountFen",Long.toString(q.amounts().discountFen()),"payableAmountFen",Long.toString(q.amounts().payableAmountFen()),"quoteHash",q.quoteHash());
  }

  @PostMapping("/api/shop/seckill/checkout")
  public Object prepare(@RequestBody JsonNode b,HttpServletRequest r){
    long user=sessions.auth(r.getHeader("Authorization")).userId();
    boolean selected=b.has("userCouponId");
    if(selected)Input.fields(b,"activityId","skuId","requestId","addressId","userCouponId","quoteHash");
    else Input.fields(b,"activityId","skuId","requestId","addressId");
    String coupon=selected?Input.uuid(Input.text(b,"userCouponId",36,36)):null;
    String hash=selected?Input.text(b,"quoteHash",64,64):null;
    long activity=Input.id(b,"activityId"),sku=Input.id(b,"skuId"),aid=Input.id(b,"addressId");
    String request=Input.uuid(Input.text(b,"requestId",36,36));
    store.transaction(()->{
      store.one("SELECT id FROM users WHERE id=? FOR UPDATE",user);
      var prior=store.one("SELECT address_id,user_coupon_id,coupon_quote_hash FROM seckill_checkouts WHERE user_id=? AND activity_id=? AND sku_id=? AND request_id=?",user,activity,sku,request);
      if(prior!=null){if(Store.number(prior,"address_id")!=aid||!java.util.Objects.equals(coupon,prior.get("user_coupon_id"))||!java.util.Objects.equals(hash,prior.get("coupon_quote_hash")))throw new Fault(409,"CHECKOUT_CONFLICT");return null;}
      var address=store.one("SELECT recipient,phone,address FROM shop_addresses WHERE id=? AND user_id=?",aid,user);
      if(address==null)throw new Fault(404,"ADDRESS_NOT_FOUND");
      if(address.get("recipient").toString().isBlank()||address.get("phone").toString().trim().length()<5||address.get("address").toString().trim().length()<5)throw new Fault(409,"ADDRESS_REQUIRED");
      if(store.one("SELECT activity_id FROM activity_stock WHERE activity_id=? AND sku_id=?",activity,sku)==null)throw new Fault(404,"UNKNOWN_ACTIVITY");
      if(selected&&!hash.equals(SeckillCoupon.quote(store,user,activity,sku,coupon).quoteHash()))throw new Fault(409,"QUOTE_CHANGED");
      store.db.update("INSERT INTO seckill_checkouts(user_id,activity_id,sku_id,request_id,address_id,recipient,phone,address,created_at_ms,user_coupon_id,coupon_quote_hash) VALUES(?,?,?,?,?,?,?,?,?,?,?)",user,activity,sku,request,aid,address.get("recipient"),address.get("phone"),address.get("address"),store.now(),coupon,hash);
      return null;
    });
    // 在SQL提交后发布标记。Redis失败可用同一请求重试；消费者只相信SQL快照。
    cache.redis.opsForValue().set(cache.ledger(activity,sku)+":shipping:"+user+":"+request,"1",Duration.ofHours(24));
    return Map.of("requestId",request,"status","READY");
  }
}
