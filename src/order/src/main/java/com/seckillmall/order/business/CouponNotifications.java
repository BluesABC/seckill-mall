package com.seckillmall.order.business;

/** 到账事件写入站内收件箱；每个事件事务提交收件箱与SENT，失败仍待派发。 */
public final class CouponNotifications {
  private final Store store;
  public CouponNotifications(Store store){this.store=store;}
  public int drain(){
    int delivered=0;
    for(int i=0;i<20;i++){
      boolean found=store.transaction(()->{
        var event=store.one("SELECT id,user_coupon_id FROM coupon_outbox WHERE state='PENDING' ORDER BY created_at_ms,id LIMIT 1 FOR UPDATE SKIP LOCKED");
        if(event==null)return false;
        var coupon=store.one("SELECT u.user_id,t.title FROM user_coupons u JOIN coupon_campaigns c ON c.id=u.campaign_id JOIN coupon_templates t ON t.id=c.template_id WHERE u.id=?",event.get("user_coupon_id"));
        if(coupon==null)throw new IllegalStateException("COUPON_NOTICE_SOURCE_MISSING");
        store.db.update("INSERT INTO coupon_notifications(id,user_id,user_coupon_id,title,created_at_ms) VALUES(?,?,?,?,?) ON DUPLICATE KEY UPDATE id=id",event.get("id"),coupon.get("user_id"),event.get("user_coupon_id"),coupon.get("title"),store.now());
        store.db.update("UPDATE coupon_outbox SET state='SENT',sent_at_ms=? WHERE id=?",store.now(),event.get("id"));return true;
      });
      if(!found)break;delivered++;
    }
    return delivered;
  }
}
