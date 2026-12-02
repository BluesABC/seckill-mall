package com.seckillmall.order.business;

import java.nio.charset.StandardCharsets;
import java.util.*;

/** 定向发券批次；每个用户独立提交，共享发放事务与额度，恢复保持原请求键。 */
public final class CouponBatches {
  private final Store store;private final CouponIssuance issuance;
  public CouponBatches(Store store){this.store=store;this.issuance=new CouponIssuance(store);}

  /** 原批次内容不可改写；先持久化名单，再执行，断开HTTP不会丢失待处理目标。 */
  public Map<String,Object> create(long actor,String id,long campaign,String reason,List<Long> targets){
    Input.uuid(id);
    if(actor<=0||campaign<=0||reason==null||reason.isBlank()||reason.length()>300||targets==null||targets.isEmpty()||targets.size()>100||targets.stream().anyMatch(u->u==null||u<=0))throw new Fault(400,"INVALID_COUPON_BATCH");
    SortedSet<Long> users=new TreeSet<>(targets);
    String fingerprint=Cache.hash(campaign+"\n"+reason+"\n"+users);
    store.transaction(()->{
      store.one("SELECT id FROM users WHERE id=? FOR UPDATE",actor);
      var prior=store.one("SELECT * FROM coupon_issue_batches WHERE id=?",id);
      if(prior!=null){
        if(Store.number(prior,"actor_id")!=actor||!fingerprint.equals(prior.get("fingerprint")))throw new Fault(409,"IDEMPOTENCY_CONFLICT");
        return null;
      }
      var activity=store.one("SELECT mode FROM coupon_campaigns WHERE id=?",campaign);
      if(activity==null)throw new Fault(404,"CAMPAIGN_NOT_FOUND");
      if(!"DIRECT".equals(activity.get("mode")))throw new Fault(409,"CLAIM_CHANNEL_MISMATCH");
      for(long user:users)if(store.one("SELECT id FROM users WHERE id=? AND enabled=1",user)==null)throw new Fault(400,"BATCH_USER_NOT_FOUND");
      long now=store.now();
      store.db.update("INSERT INTO coupon_issue_batches(id,campaign_id,actor_id,reason,fingerprint,created_at_ms,updated_at_ms) VALUES(?,?,?,?,?,?,?)",id,campaign,actor,reason,fingerprint,now,now);
      for(long user:users)store.db.update("INSERT INTO coupon_issue_targets(batch_id,user_id,updated_at_ms) VALUES(?,?,?)",id,user,now);
      return null;
    });
    return process(id);
  }

  /** 并发续跑使用相同请求ID，发券层负责串行化；未知异常保留目标待恢复。 */
  public Map<String,Object> process(String id){
    Input.uuid(id);var batch=store.one("SELECT * FROM coupon_issue_batches WHERE id=?",id);
    if(batch==null)throw new Fault(404,"BATCH_NOT_FOUND");
    long campaign=Store.number(batch,"campaign_id");
    var targets=store.db.queryForList("SELECT user_id FROM coupon_issue_targets WHERE batch_id=? AND state<>'SUCCEEDED' ORDER BY user_id LIMIT 100",id);
    for(var target:targets){
      long user=Store.number(target,"user_id");
      String request=UUID.nameUUIDFromBytes(("coupon-batch:"+id+":"+user).getBytes(StandardCharsets.UTF_8)).toString();
      try{
        var result=issuance.issue(user,campaign,request,CouponIssuance.Channel.DIRECT);
        boolean success="SUCCEEDED".equals(result.get("state"));
        store.db.update("UPDATE coupon_issue_targets SET state=?,failure_code=?,updated_at_ms=? WHERE batch_id=? AND user_id=? AND state<>'SUCCEEDED'",success?"SUCCEEDED":"FAILED",success?null:Objects.toString(result.get("failureCode"),"CLAIM_NOT_SUCCEEDED"),store.now(),id,user);
      }catch(Fault error){
        store.db.update("UPDATE coupon_issue_targets SET state='FAILED',failure_code=?,updated_at_ms=? WHERE batch_id=? AND user_id=? AND state<>'SUCCEEDED'",error.code,store.now(),id,user);
      }
    }
    store.db.update("UPDATE coupon_issue_batches SET state=CASE WHEN EXISTS (SELECT 1 FROM coupon_issue_targets t WHERE t.batch_id=? AND t.state<>'SUCCEEDED') THEN 'PARTIAL' ELSE 'COMPLETED' END,updated_at_ms=? WHERE id=?",id,store.now(),id);
    return get(id);
  }
  public Map<String,Object> get(String id){
    var row=store.one("SELECT * FROM coupon_issue_batches WHERE id=?",Input.uuid(id));
    if(row==null)throw new Fault(404,"BATCH_NOT_FOUND");
    return Map.of("batch",Store.wire(row),"items",store.db.queryForList("SELECT user_id AS userId,state,failure_code AS failureCode FROM coupon_issue_targets WHERE batch_id=? ORDER BY user_id",id).stream().map(Store::wire).toList());
  }
}
