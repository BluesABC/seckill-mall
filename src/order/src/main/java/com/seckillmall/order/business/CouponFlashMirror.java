package com.seckillmall.order.business;

import java.util.*;

/** 持久终态恢复派发；数据库先提交，缓存不确定时原结果保持待镜像，不再次发券。 */
public final class CouponFlashMirror {
  private final Store store;private final Cache cache;
  public CouponFlashMirror(Store store,Cache cache){this.store=store;this.cache=cache;}
  public int drain(){
    int mirrored=0;
    var rows=store.db.queryForList("SELECT * FROM coupon_reservation_results WHERE mirrored=0 ORDER BY created_at_ms,reservation_id LIMIT 20");
    for(var row:rows){
      String ledger=cache.prefix+":coupon:{"+row.get("campaign_id")+"}:ledger";
      var result=cache.lua("coupon_result",ledger,row.get("epoch").toString(),row.get("user_id").toString(),row.get("request_id").toString(),row.get("reservation_id").toString(),row.get("state").toString(),Objects.toString(row.get("user_coupon_id"),""),Objects.toString(row.get("failure_code"),""));
      if(!Set.of("UPDATED","REPLAY").contains(result.get(0)))throw new Fault(409,"COUPON_MIRROR_"+result.get(0));
      store.db.update("UPDATE coupon_reservation_results SET mirrored=1 WHERE reservation_id=? AND payload_hash=?",row.get("reservation_id"),row.get("payload_hash"));mirrored++;
    }
    return mirrored;
  }
}
