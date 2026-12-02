package com.seckillmall.order.business;

import java.util.*;

/** 用户券与订单状态绑定；必须在持有订单行锁的同一事务中调用核销和释放。 */
public final class CouponLifecycle {
  private final Store store;
  public CouponLifecycle(Store store){this.store=store;}
  private static String table(String kind){
    if("SHOP".equals(kind))return "shop_orders";
    if("SECKILL".equals(kind))return "orders";
    throw new Fault(400,"INVALID_ORDER_KIND");
  }

  /** 调用方完成规则/金额复核后锁券；条件更新防止同券被多个订单占用。 */
  public void lock(long user,String coupon,String kind,String order){
    table(kind);Input.uuid(coupon);Input.uuid(order);
    var row=store.one("SELECT * FROM user_coupons WHERE id=? AND user_id=? FOR UPDATE",coupon,user);
    if(row==null)throw new Fault(404,"COUPON_NOT_FOUND");
    if(!"AVAILABLE".equals(row.get("state")))throw new Fault(409,"COUPON_NOT_AVAILABLE");
    long version=Math.addExact(Store.number(row,"lock_version"),1),now=store.now();
    var rule=store.one("SELECT t.valid_from_ms,t.valid_until_ms,t.allow_seckill FROM coupon_campaigns c JOIN coupon_templates t ON t.id=c.template_id WHERE c.id=?",row.get("campaign_id"));
    if(rule==null||now<Store.number(rule,"valid_from_ms")||now>=Store.number(rule,"valid_until_ms"))throw new Fault(409,"COUPON_NOT_VALID_NOW");
    if("SECKILL".equals(kind)&&!Store.flag(rule,"allow_seckill"))throw new Fault(409,"COUPON_SECKILL_DISABLED");
    if(store.db.update("UPDATE user_coupons SET state='LOCKED',order_kind=?,locked_order_id=?,lock_version=?,locked_at_ms=? WHERE id=? AND user_id=? AND state='AVAILABLE'",kind,order,version,now,coupon,user)!=1)throw new Fault(409,"COUPON_NOT_AVAILABLE");
    event(coupon,kind,order,version,"LOCK",now);
  }

  /** 支付事实已在同事务确认；已用重复通知不重复记账，缺失绑定失败回滚支付更新。 */
  public void useForOrder(String kind,String order){
    String table=table(kind);Input.uuid(order);
    var o=store.one("SELECT user_coupon_id,status FROM "+table+" WHERE id=?",order);
    if(o==null)throw new Fault(404,"ORDER_NOT_FOUND");
    if(o.get("user_coupon_id")==null)return;
    if(!Set.of("PAID","SHIPPED","DELIVERED","REFUNDED").contains(o.get("status")))throw new Fault(409,"ORDER_NOT_PAID");
    String coupon=o.get("user_coupon_id").toString();
    var row=store.one("SELECT * FROM user_coupons WHERE id=? FOR UPDATE",coupon);
    if(row==null||!order.equals(row.get("locked_order_id"))||!kind.equals(row.get("order_kind")))throw new Fault(409,"COUPON_BINDING_CONFLICT");
    if("USED".equals(row.get("state")))return;
    if(!"LOCKED".equals(row.get("state")))throw new Fault(409,"COUPON_BINDING_CONFLICT");
    long now=store.now();store.db.update("UPDATE user_coupons SET state='USED',used_at_ms=? WHERE id=?",now,coupon);
    event(coupon,kind,order,Store.number(row,"lock_version"),"USE",now);
  }

  /** 只释放真正CLOSED订单；已支付退款保持USED，旧关闭操作不能解锁后来复用的券。 */
  public void releaseForOrder(String kind,String order){
    String table=table(kind);Input.uuid(order);
    var o=store.one("SELECT user_coupon_id,status FROM "+table+" WHERE id=?",order);
    if(o==null||o.get("user_coupon_id")==null||!"CLOSED".equals(o.get("status")))return;
    String coupon=o.get("user_coupon_id").toString();
    var row=store.one("SELECT u.*,t.valid_until_ms FROM user_coupons u JOIN coupon_campaigns c ON c.id=u.campaign_id JOIN coupon_templates t ON t.id=c.template_id WHERE u.id=? FOR UPDATE",coupon);
    if(row==null)throw new Fault(409,"COUPON_BINDING_CONFLICT");
    if(!"LOCKED".equals(row.get("state"))||!order.equals(row.get("locked_order_id"))||!kind.equals(row.get("order_kind")))return;
    long now=store.now();String state=now>=Store.number(row,"valid_until_ms")?"EXPIRED":"AVAILABLE";
    store.db.update("UPDATE user_coupons SET state=?,locked_order_id=NULL,order_kind=NULL,locked_at_ms=NULL WHERE id=?",state,coupon);
    event(coupon,kind,order,Store.number(row,"lock_version"),"RELEASE",now);
  }
  private void event(String coupon,String kind,String order,long version,String action,long now){
    store.db.update("INSERT INTO coupon_usages(user_coupon_id,order_id,order_kind,lock_version,action,created_at_ms) VALUES(?,?,?,?,?,?)",coupon,order,kind,version,action,now);
  }
}
