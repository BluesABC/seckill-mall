package com.seckillmall.order.business;

import java.util.*;

/** 发券事务核心：所有普通/定向发放共用活动额度，通知仅写事务outbox。 */
public final class CouponIssuance {
  public enum Channel { PUBLIC, DIRECT }
  private final Store store;
  public CouponIssuance(Store store) { this.store=store; }

  /**
   * userId来自认证或已授权的后台批次，不取自普通领取请求正文。
   * 用户行→活动行固定锁序，使重复请求/同用户同活动领取串行化。
   */
  public Map<String,Object> issue(long userId,long campaignId,String requestId,Channel channel) {
    Input.uuid(requestId);
    if(userId<=0||campaignId<=0||channel==null) throw new Fault(400,"INVALID_ARGUMENT");
    return store.transaction(()->{
      var user=store.one("SELECT id,enabled FROM users WHERE id=? FOR UPDATE",userId);
      if(user==null||!Store.flag(user,"enabled"))throw new Fault(404,"USER_NOT_FOUND");
      var request=store.one("SELECT * FROM coupon_claims WHERE request_id=?",requestId);
      if(request!=null){
        if(Store.number(request,"user_id")!=userId)throw new Fault(404,"CLAIM_NOT_FOUND");
        if(Store.number(request,"campaign_id")!=campaignId)throw new Fault(409,"IDEMPOTENCY_CONFLICT");
        return result(request,userId);
      }
      var campaign=store.one("SELECT * FROM coupon_campaigns WHERE id=? FOR UPDATE",campaignId);
      if(campaign==null)throw new Fault(404,"CAMPAIGN_NOT_FOUND");
      var prior=store.one("SELECT * FROM coupon_claims WHERE campaign_id=? AND user_id=?",campaignId,userId);
      if(prior!=null)return result(prior,userId);
      long now=store.now();
      if(!"ACTIVE".equals(campaign.get("state")))throw new Fault(409,"CAMPAIGN_NOT_ACTIVE");
      if(!channel.name().equals(campaign.get("mode")))throw new Fault(409,"CLAIM_CHANNEL_MISMATCH");
      if(now<Store.number(campaign,"claim_from_ms")||now>=Store.number(campaign,"claim_until_ms"))
        throw new Fault(409,"CLAIM_WINDOW_CLOSED");
      var template=store.one("SELECT * FROM coupon_templates WHERE id=?",campaign.get("template_id"));
      if(template==null||now>=Store.number(template,"valid_until_ms"))throw new Fault(409,"COUPON_EXPIRED");
      int changed=store.db.update("UPDATE coupon_campaigns SET issued_count=issued_count+1 WHERE id=? AND issued_count<total_count",campaignId);
      if(changed!=1)throw new Fault(409,"COUPON_SOLD_OUT");
      String coupon=UUID.randomUUID().toString();
      store.db.update("INSERT INTO coupon_claims(request_id,campaign_id,user_id,state,created_at_ms,updated_at_ms) VALUES(?,?,?,'SUCCEEDED',?,?)",requestId,campaignId,userId,now,now);
      store.db.update("INSERT INTO user_coupons(id,campaign_id,user_id,claim_request_id,created_at_ms) VALUES(?,?,?,?,?)",coupon,campaignId,userId,requestId,now);
      store.db.update("INSERT INTO coupon_outbox(id,user_coupon_id,kind,created_at_ms) VALUES(?,?,'ISSUED',?)",UUID.randomUUID().toString(),coupon,now);
      return Map.of("requestId",requestId,"state","SUCCEEDED","userCouponId",coupon);
    });
  }

  /** 重试返回原持久结果；本方法不触发通知、重新扣额度或生成新用户券。 */
  private Map<String,Object> result(Map<String,Object> claim,long userId) {
    String request=claim.get("request_id").toString();
    var coupon=store.one("SELECT id FROM user_coupons WHERE claim_request_id=? AND user_id=?",request,userId);
    Map<String,Object> out=new LinkedHashMap<>();out.put("requestId",request);out.put("state",claim.get("state"));
    if(coupon!=null)out.put("userCouponId",coupon.get("id"));
    if(claim.get("failure_code")!=null)out.put("failureCode",claim.get("failure_code"));
    return out;
  }
}
