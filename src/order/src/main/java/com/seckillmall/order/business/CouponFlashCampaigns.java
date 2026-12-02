package com.seckillmall.order.business;

import java.nio.file.*;
import java.util.*;

/** 抢券发布Saga：DB版本→PREPARING账本→DB活动发布→Redis激活，不覆盖在途预占。 */
public final class CouponFlashCampaigns {
  private final Store store;private final Cache cache;private final String directory;
  public CouponFlashCampaigns(Store store,Cache cache,String directory){this.store=store;this.cache=cache;this.directory=directory;}
  private String script(String name){try{return Files.readString(Path.of(directory,name+".lua"));}catch(java.io.IOException error){throw new IllegalStateException("COUPON_LUA_MISSING",error);}}
  private String key(long id){return cache.prefix+":coupon:{"+id+"}:ledger";}
  public Map<String,Object> publish(long id){
    var preparation=store.transaction(()->{
      var campaign=store.one("SELECT c.*,t.rule_version FROM coupon_campaigns c JOIN coupon_templates t ON t.id=c.template_id WHERE c.id=? FOR UPDATE",id);
      if(campaign==null)throw new Fault(404,"CAMPAIGN_NOT_FOUND");
      if(!"FLASH".equals(campaign.get("mode")))throw new Fault(409,"CLAIM_CHANNEL_MISMATCH");
      if(!Set.of("DRAFT","ACTIVE").contains(campaign.get("state"))||store.now()>=Store.number(campaign,"claim_until_ms"))throw new Fault(409,"CAMPAIGN_STATE_CONFLICT");
      var runtime=store.one("SELECT * FROM coupon_flash_runtime WHERE campaign_id=? FOR UPDATE",id);
      boolean created=runtime==null;
      if(created){
        if(Store.number(campaign,"issued_count")!=0)throw new Fault(409,"LEDGER_RECOVERY_REQUIRED");
        long now=store.now();String epoch=UUID.randomUUID().toString();
        store.db.update("INSERT INTO coupon_flash_runtime(campaign_id,epoch,initial_count,created_at_ms,updated_at_ms) VALUES(?,?,?,?,?)",id,epoch,campaign.get("total_count"),now,now);
        runtime=store.one("SELECT * FROM coupon_flash_runtime WHERE campaign_id=?",id);
      }
      if("STOPPED".equals(runtime.get("state")))throw new Fault(409,"CAMPAIGN_STATE_CONFLICT");
      return Map.of("campaign",campaign,"runtime",runtime,"created",created);
    });
    @SuppressWarnings("unchecked") var campaign=(Map<String,Object>)preparation.get("campaign");
    @SuppressWarnings("unchecked") var runtime=(Map<String,Object>)preparation.get("runtime");
    String ledger=key(id),epoch=runtime.get("epoch").toString();
    // 首次调用以外，缺失账本可能丢过在途请求，绝不能从issued_count推测剩余量。
    if(!Boolean.TRUE.equals(preparation.get("created"))&&!Boolean.TRUE.equals(cache.redis.hasKey(ledger)))throw new Fault(409,"LEDGER_RECOVERY_REQUIRED");
    var loaded=cache.eval(script("coupon_preload"),ledger,Long.toString(id),campaign.get("rule_version").toString(),epoch,campaign.get("claim_from_ms").toString(),campaign.get("claim_until_ms").toString(),runtime.get("initial_count").toString());
    if(!Set.of("INITIALIZED","REPLAY").contains(loaded.get(0)))throw new Fault(409,"LEDGER_CONFLICT");
    store.transaction(()->{
      var row=store.one("SELECT state FROM coupon_campaigns WHERE id=? FOR UPDATE",id);
      if(!Set.of("DRAFT","ACTIVE").contains(row.get("state")))throw new Fault(409,"CAMPAIGN_STATE_CONFLICT");
      store.db.update("UPDATE coupon_campaigns SET state='ACTIVE' WHERE id=?",id);return null;
    });
    var activated=cache.eval(script("coupon_control"),ledger,epoch,"ACTIVE");
    if(!Set.of("UPDATED","REPLAY").contains(activated.get(0)))throw new Fault(409,"LEDGER_ACTIVATION_FAILED");
    store.db.update("UPDATE coupon_flash_runtime SET state='READY',updated_at_ms=? WHERE campaign_id=? AND epoch=? AND state='PREPARING'",store.now(),id,epoch);
    cache.redis.opsForSet().add(cache.prefix+":coupon_ledgers",ledger);
    return Map.of("campaignId",Long.toString(id),"state","ACTIVE","epoch",epoch);
  }
  public Map<String,Object> stop(long id){
    String epoch=store.transaction(()->{
      var campaign=store.one("SELECT mode FROM coupon_campaigns WHERE id=? FOR UPDATE",id);
      if(campaign==null)throw new Fault(404,"CAMPAIGN_NOT_FOUND");
      if(!"FLASH".equals(campaign.get("mode")))throw new Fault(409,"CLAIM_CHANNEL_MISMATCH");
      var runtime=store.one("SELECT epoch FROM coupon_flash_runtime WHERE campaign_id=? FOR UPDATE",id);
      store.db.update("UPDATE coupon_campaigns SET state='STOPPED' WHERE id=?",id);
      store.db.update("UPDATE coupon_flash_runtime SET state='STOPPED',updated_at_ms=? WHERE campaign_id=?",store.now(),id);
      return runtime==null?"":runtime.get("epoch").toString();
    });
    if(!epoch.isEmpty()){
      var reply=cache.eval(script("coupon_control"),key(id),epoch,"STOPPED");
      if(!Set.of("UPDATED","REPLAY","NOT_READY").contains(reply.get(0)))throw new Fault(409,"LEDGER_STOP_FAILED");
    }
    return Map.of("campaignId",Long.toString(id),"state","STOPPED");
  }
}
