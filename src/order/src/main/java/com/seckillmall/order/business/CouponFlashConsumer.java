package com.seckillmall.order.business;

import java.util.*;

/** 抢券持久终态与发券同事务提交；调用方仅在提交后ACK，不把缓存超时当失败。 */
public final class CouponFlashConsumer {
  private final Store store;private final Cache cache;
  public CouponFlashConsumer(Store store,Cache cache){this.store=store;this.cache=cache;}
  public Map<String,Object> accept(CouponReservedEvent event){
    String hash=Cache.hash(event.toString());
    return store.transaction(()->{
      var user=store.one("SELECT id,enabled FROM users WHERE id=? FOR UPDATE",event.userId());
      if(user==null)throw new Fault(404,"COUPON_EVENT_USER_MISSING");
      var prior=store.one("SELECT * FROM coupon_reservation_results WHERE reservation_id=? OR request_id=?",event.reservationId(),event.requestId());
      if(prior!=null){if(!hash.equals(prior.get("payload_hash")))throw new Fault(409,"COUPON_EVENT_CONFLICT");return prior;}
      String ledger=cache.prefix+":coupon:{"+event.campaignId()+"}:ledger";
      Object origin=cache.redis.opsForHash().get(ledger,"pending:"+event.reservationId());
      if(origin==null||!event.equals(CouponReservedEvent.parse(cache.json(origin.toString()))))throw new Fault(409,"COUPON_ORIGIN_MISMATCH");
      var campaign=store.one("SELECT * FROM coupon_campaigns WHERE id=? FOR UPDATE",event.campaignId());
      if(campaign==null)throw new Fault(404,"COUPON_EVENT_CAMPAIGN_MISSING");
      var runtime=store.one("SELECT * FROM coupon_flash_runtime WHERE campaign_id=? FOR UPDATE",event.campaignId());
      var rule=store.one("SELECT * FROM coupon_templates WHERE id=?",campaign.get("template_id"));
      long now=store.now();String failure=null;
      if(!"FLASH".equals(campaign.get("mode")))failure="CLAIM_CHANNEL_MISMATCH";
      else if(runtime==null||!event.epoch().equals(runtime.get("epoch")))failure="STALE_EPOCH";
      else if(rule==null||event.ruleVersion()!=Store.number(rule,"rule_version"))failure="STALE_COUPON_RULE";
      else if(!Store.flag(user,"enabled"))failure="USER_DISABLED";
      else if(event.createdAtMs()<Store.number(campaign,"claim_from_ms")||event.createdAtMs()>=Store.number(campaign,"claim_until_ms")||event.createdAtMs()>now+5000)failure="CLAIM_WINDOW_CLOSED";
      else if(!"ACTIVE".equals(campaign.get("state"))&&!("STOPPED".equals(campaign.get("state"))&&"STOPPED".equals(runtime.get("state"))&&event.createdAtMs()<=Store.number(runtime,"updated_at_ms")))failure="CAMPAIGN_NOT_ACTIVE";
      else if(now>=Store.number(rule,"valid_until_ms"))failure="COUPON_EXPIRED";
      var claimed=store.one("SELECT request_id FROM coupon_claims WHERE campaign_id=? AND user_id=?",event.campaignId(),event.userId());
      if(claimed!=null)failure="ALREADY_CLAIMED";
      if(failure==null&&store.db.update("UPDATE coupon_campaigns SET issued_count=issued_count+1 WHERE id=? AND issued_count<total_count",event.campaignId())!=1)failure="COUPON_SOLD_OUT";
      String coupon=null;
      if(failure==null){
        coupon=UUID.randomUUID().toString();
        store.db.update("INSERT INTO coupon_claims(request_id,campaign_id,user_id,reservation_id,state,created_at_ms,updated_at_ms) VALUES(?,?,?,?,'SUCCEEDED',?,?)",event.requestId(),event.campaignId(),event.userId(),event.reservationId(),now,now);
        store.db.update("INSERT INTO user_coupons(id,campaign_id,user_id,claim_request_id,created_at_ms) VALUES(?,?,?,?,?)",coupon,event.campaignId(),event.userId(),event.requestId(),now);
        store.db.update("INSERT INTO coupon_outbox(id,user_coupon_id,kind,created_at_ms) VALUES(?,?,'ISSUED',?)",UUID.randomUUID().toString(),coupon,now);
      }
      store.db.update("INSERT INTO coupon_reservation_results(reservation_id,request_id,campaign_id,user_id,epoch,payload_hash,state,failure_code,user_coupon_id,created_at_ms) VALUES(?,?,?,?,?,?,?,?,?,?)",event.reservationId(),event.requestId(),event.campaignId(),event.userId(),event.epoch(),hash,failure==null?"SUCCEEDED":"FAILED",failure,coupon,now);
      return store.one("SELECT * FROM coupon_reservation_results WHERE reservation_id=?",event.reservationId());
    });
  }
}
