package com.seckillmall.order.business;

import com.fasterxml.jackson.databind.JsonNode;
import jakarta.servlet.http.HttpServletRequest;
import java.util.*;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.web.bind.annotation.*;

/** 售后与人工工单事务；申请不修改付款和库存，资金结果仍由支付服务负责。 */
@RestController
@ConditionalOnProperty(name="mall.business-enabled",havingValue="true")
public class SupportCases {
  private final Store store;
  private final Sessions sessions;
  public SupportCases(Store store,Sessions sessions){this.store=store;this.sessions=sessions;}
  private long user(HttpServletRequest r){return sessions.auth(r.getHeader("Authorization")).userId();}
  private Map<String,Object> owned(String id,long u){
    var row=store.one("SELECT * FROM support_cases WHERE id=? AND user_id=?",Input.uuid(id),u);
    if(row==null)throw new Fault(404,"NOT_FOUND");return Store.wire(row);
  }
  @GetMapping("/api/support/cases")
  public Object list(HttpServletRequest r){return Map.of("items",store.db.queryForList("SELECT * FROM support_cases WHERE user_id=? ORDER BY created_at_ms DESC LIMIT 100",user(r)).stream().map(Store::wire).toList());}
  @GetMapping("/api/support/cases/{id}")
  public Object get(@PathVariable String id,HttpServletRequest r){return owned(id,user(r));}
  /** 用户锁串行化重复申请；退款资格和订单归属在Java中重新检查。 */
  @PostMapping("/api/support/cases")
  public Object create(@RequestBody JsonNode b,HttpServletRequest r){
    long u=user(r);Input.fields(b,"kind","orderId","reason","idempotencyKey");
    String kind=Input.text(b,"kind",5,6),order=Input.text(b,"orderId",0,36),reason=Input.text(b,"reason",1,500),key=Input.uuid(Input.text(b,"idempotencyKey",36,36));
    if(!Set.of("REFUND","RETURN","HUMAN").contains(kind))throw new Fault(400,"INVALID_ARGUMENT");
    if(!kind.equals("HUMAN"))Input.uuid(order);
    return store.transaction(()->{
      store.one("SELECT id FROM users WHERE id=? FOR UPDATE",u);
      var prior=store.one("SELECT * FROM support_cases WHERE user_id=? AND retry_key=?",u,key);
      if(prior!=null){if(!kind.equals(prior.get("kind"))||!Objects.equals(order,Objects.toString(prior.get("order_id"),""))||!reason.equals(prior.get("reason")))throw new Fault(409,"IDEMPOTENCY_CONFLICT");return Store.wire(prior);}
      if(!kind.equals("HUMAN")){
        var o=store.one("SELECT * FROM shop_orders WHERE id=? AND user_id=? FOR UPDATE",order,u);
        if(o==null)throw new Fault(404,"NOT_FOUND");
        String state=o.get("status").toString();
        if(kind.equals("REFUND")&&!state.equals("PAID"))throw new Fault(409,"REFUND_NOT_ALLOWED");
        if(kind.equals("RETURN")&&(!state.equals("DELIVERED")||store.now()-Store.number(o,"delivered_at_ms")>7L*86400000))throw new Fault(409,"RETURN_NOT_ALLOWED");
        var active=store.one("SELECT * FROM support_cases WHERE order_id=? AND user_id=? AND state NOT IN ('REJECTED','CLOSED')",order,u);
        if(active!=null)throw new Fault(409,"CASE_ALREADY_OPEN");
      }
      String id=UUID.randomUUID().toString();long now=store.now();
      store.db.update("INSERT INTO support_cases(id,user_id,order_id,kind,reason,retry_key,created_at_ms,updated_at_ms) VALUES(?,?,?,?,?,?,?,?)",id,u,order.isEmpty()?null:order,kind,reason,key,now,now);
      event(id,u,"SUBMITTED");return owned(id,u);
    });
  }
  private void event(String id,long u,String state){store.db.update("INSERT INTO support_case_events(case_id,actor_id,state,created_at_ms) VALUES(?,?,?,?)",id,u,state,store.now());}
  /** 演示支付结算：锁订单后锁工单，退款与库存回补同一事务，真实微信绝不走此入口。 */
  @PostMapping("/api/admin/support/cases/{id}/settle")
  public Object settle(@PathVariable String id,HttpServletRequest r){
    var identity=sessions.auth(r.getHeader("Authorization"));identity.admin();Input.uuid(id);
    return store.transaction(()->{
      var seed=store.one("SELECT order_id FROM support_cases WHERE id=?",id);if(seed==null||seed.get("order_id")==null)throw new Fault(404,"NOT_FOUND");
      var order=store.one("SELECT * FROM shop_orders WHERE id=? FOR UPDATE",seed.get("order_id"));
      var c=store.one("SELECT * FROM support_cases WHERE id=? FOR UPDATE",id);
      if("CLOSED".equals(c.get("state")))return Store.wire(c);
      if(!"REFUND_PENDING".equals(c.get("state")))throw new Fault(409,"STATE_CONFLICT");
      PaymentGuard.noIntent(store,"SHOP",order.get("id").toString());
      if(PaymentGuard.realMode()||"WECHAT".equals(order.get("provider")))throw new Fault(409,"USE_WECHAT_PAYMENT");
      String state=order.get("status").toString();
      if(!state.equals("PAID")&&!(state.equals("DELIVERED")&&"RETURN".equals(c.get("kind"))))throw new Fault(409,"REFUND_NOT_ALLOWED");
      store.db.update("UPDATE shop_orders SET status='REFUNDED',refund_id=?,refunded_at_ms=? WHERE id=?",id,store.now(),order.get("id"));
      for(var item:store.db.queryForList("SELECT sku_id,quantity FROM shop_items WHERE order_id=? ORDER BY sku_id",order.get("id")))
        store.db.update("UPDATE skus SET unallocated_stock=unallocated_stock+?,version=version+1 WHERE id=?",item.get("quantity"),item.get("sku_id"));
      store.db.update("UPDATE support_cases SET state='CLOSED',updated_at_ms=? WHERE id=?",store.now(),id);event(id,identity.userId(),"CLOSED");
      return Store.wire(store.one("SELECT * FROM support_cases WHERE id=?",id));
    });
  }
  /** 管理员审核及收货只推进售后状态，不把审核通过伪装成退款到账。 */
  @PostMapping("/api/admin/support/cases/{id}/{action}")
  public Object review(@PathVariable String id,@PathVariable String action,@RequestBody JsonNode b,HttpServletRequest r){
    var identity=sessions.auth(r.getHeader("Authorization"));identity.admin();Input.uuid(id);
    Input.fields(b,"returnAddress");String address=Input.text(b,"returnAddress",0,500);
    return store.transaction(()->{
      var row=store.one("SELECT * FROM support_cases WHERE id=? FOR UPDATE",id);if(row==null)throw new Fault(404,"NOT_FOUND");
      String current=row.get("state").toString(),kind=row.get("kind").toString();
      String next=switch(action){case "approve"->kind.equals("REFUND")?"REFUND_PENDING":"APPROVED";case "reject"->"REJECTED";case "receive"->"RECEIVED";case "refund-request"->"REFUND_PENDING";case "close"->"CLOSED";default->throw new Fault(400,"INVALID_ARGUMENT");};
      if(current.equals(next))return Store.wire(row);
      boolean valid=(Set.of("approve","reject").contains(action)&&current.equals("SUBMITTED"))||(action.equals("receive")&&current.equals("RETURNING"))||(action.equals("refund-request")&&current.equals("RECEIVED"))||(action.equals("close")&&kind.equals("HUMAN")&&Set.of("SUBMITTED","APPROVED").contains(current));
      if(!valid)throw new Fault(409,"STATE_CONFLICT");
      if(action.equals("approve")&&kind.equals("RETURN")&&address.isBlank())throw new Fault(400,"RETURN_ADDRESS_REQUIRED");
      store.db.update("UPDATE support_cases SET state=?,return_address=?,updated_at_ms=? WHERE id=?",next,address.isEmpty()?row.get("return_address"):address,store.now(),id);
      event(id,identity.userId(),next);return Store.wire(store.one("SELECT * FROM support_cases WHERE id=?",id));
    });
  }
  @GetMapping("/api/admin/support/cases")
  public Object adminList(HttpServletRequest r){sessions.auth(r.getHeader("Authorization")).admin();return Map.of("items",store.db.queryForList("SELECT * FROM support_cases ORDER BY created_at_ms DESC LIMIT 100").stream().map(Store::wire).toList());}
  /** 仅本人获批退货单可提交物流；重放同物流无副作用，禁止覆盖既有运单。 */
  @PostMapping("/api/support/cases/{id}/tracking")
  public Object tracking(@PathVariable String id,@RequestBody JsonNode b,HttpServletRequest r){
    long u=user(r);Input.uuid(id);Input.fields(b,"carrier","tracking");String carrier=Input.text(b,"carrier",1,60),tracking=Input.text(b,"tracking",1,100);
    return store.transaction(()->{
      var row=store.one("SELECT * FROM support_cases WHERE id=? AND user_id=? FOR UPDATE",id,u);if(row==null)throw new Fault(404,"NOT_FOUND");
      if("RETURNING".equals(row.get("state"))&&carrier.equals(row.get("carrier"))&&tracking.equals(row.get("tracking")))return Store.wire(row);
      if(!"RETURN".equals(row.get("kind"))||!"APPROVED".equals(row.get("state")))throw new Fault(409,"STATE_CONFLICT");
      store.db.update("UPDATE support_cases SET state='RETURNING',carrier=?,tracking=?,updated_at_ms=? WHERE id=?",carrier,tracking,store.now(),id);event(id,u,"RETURNING");return owned(id,u);
    });
  }
}
