package com.seckillmall.order.business;

import com.fasterxml.jackson.databind.JsonNode;
import jakarta.servlet.http.HttpServletRequest;
import java.util.*;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.web.bind.annotation.*;

/** 优惠券用户入口；身份不接受正文覆盖，FLASH发放另走可靠预占链路。 */
@RestController
@ConditionalOnProperty(name="mall.business-enabled",havingValue="true")
public class CouponApi {
  private final Store store;
  private final Sessions sessions;
  private final CouponIssuance issuance;
  public CouponApi(Store store,Sessions sessions) {
    this.store=store;this.sessions=sessions;this.issuance=new CouponIssuance(store);
  }
  private long user(HttpServletRequest request) {
    return sessions.auth(request.getHeader("Authorization")).userId();
  }
  private static void page(int limit,long before) {
    if(limit<1||limit>100||before<0)throw new Fault(400,"INVALID_PAGINATION");
  }

  @GetMapping("/api/me/coupon-notifications")
  public Object notifications(HttpServletRequest request,@RequestParam(defaultValue="") String before){
    long owner=user(request);if(!before.isEmpty())Input.uuid(before);
    var rows=store.db.queryForList("SELECT id,user_coupon_id AS userCouponId,title,created_at_ms AS createdAtMs,read_at_ms AS readAtMs FROM coupon_notifications WHERE user_id=? AND (?='' OR id<?) ORDER BY id DESC LIMIT 51",owner,before,before);
    boolean more=rows.size()>50;if(more)rows=rows.subList(0,50);
    Map<String,Object> out=new LinkedHashMap<>();out.put("items",rows.stream().map(Store::wire).toList());out.put("nextBefore",more?rows.get(rows.size()-1).get("id"):null);return out;
  }
  @PostMapping("/api/me/coupon-notifications/{id}/read")
  public Object readNotification(@PathVariable String id,HttpServletRequest request){
    long owner=user(request);Input.uuid(id);
    if(store.one("SELECT id FROM coupon_notifications WHERE id=? AND user_id=?",id,owner)==null)throw new Fault(404,"NOTIFICATION_NOT_FOUND");
    store.db.update("UPDATE coupon_notifications SET read_at_ms=COALESCE(read_at_ms,?) WHERE id=? AND user_id=?",store.now(),id,owner);
    return Map.of("state","READ");
  }

  /** 活动只展示公开入口，定向活动不进入领券中心；时间由MySQL统一提供。 */
  @GetMapping("/api/coupons/campaigns")
  public Object campaigns(HttpServletRequest request,@RequestParam(defaultValue="20") int limit,
                          @RequestParam(defaultValue="0") long before) {
    user(request);page(limit,before);long now=store.now();
    var rows=store.db.queryForList("""
        SELECT c.id AS campaignId,c.mode,c.state,c.total_count AS totalCount,
          c.issued_count AS issuedCount,c.claim_from_ms AS claimFromMs,c.claim_until_ms AS claimUntilMs,
          t.title,t.kind,t.face_fen AS faceFen,t.threshold_fen AS thresholdFen,
          t.scope_kind AS scopeKind,t.allow_seckill AS allowSeckill,
          t.valid_from_ms AS validFromMs,t.valid_until_ms AS validUntilMs
        FROM coupon_campaigns c JOIN coupon_templates t ON t.id=c.template_id
        WHERE c.state='ACTIVE' AND c.mode IN ('PUBLIC','FLASH') AND c.claim_until_ms>?
          AND t.valid_until_ms>? AND (?=0 OR c.id<?)
        ORDER BY c.id DESC LIMIT ?
        """,now,now,before,before,limit+1);
    boolean more=rows.size()>limit;
    if(more)rows=rows.subList(0,limit);
    Map<String,Object> out=new LinkedHashMap<>();out.put("items",rows.stream().map(Store::wire).toList());
    out.put("nextBefore",more?rows.get(rows.size()-1).get("campaignId").toString():null);return out;
  }

  @PostMapping("/api/coupons/campaigns/{id}/claims")
  public Object claim(@PathVariable String id,@RequestBody JsonNode body,HttpServletRequest request) {
    long owner=user(request);Input.fields(body,"requestId");
    return issuance.issue(owner,Input.id(id),Input.uuid(Input.text(body,"requestId",36,36)),CouponIssuance.Channel.PUBLIC);
  }

  @GetMapping("/api/coupons/claims/{requestId}")
  public Object claimResult(@PathVariable String requestId,HttpServletRequest request) {
    long owner=user(request);
    var row=store.one("""
        SELECT c.request_id AS requestId,c.campaign_id AS campaignId,c.state,c.failure_code AS failureCode,
          u.id AS userCouponId FROM coupon_claims c
        LEFT JOIN user_coupons u ON u.claim_request_id=c.request_id AND u.user_id=c.user_id
        WHERE c.request_id=? AND c.user_id=?
        """,Input.uuid(requestId),owner);
    if(row==null)row=store.one("SELECT request_id AS requestId,campaign_id AS campaignId,state,failure_code AS failureCode,user_coupon_id AS userCouponId FROM coupon_reservation_results WHERE request_id=? AND user_id=?",requestId,owner);
    if(row==null)throw new Fault(404,"CLAIM_NOT_FOUND");return Store.wire(row);
  }

  /** UUID券ID为稳定分页边界；过期通过查询派生，不改动仍绑定待支付订单的LOCKED券。 */
  @GetMapping("/api/me/coupons")
  public Object wallet(HttpServletRequest request,@RequestParam(defaultValue="20") int limit,
                       @RequestParam(defaultValue="") String before,
                       @RequestParam(defaultValue="ALL") String state) {
    long owner=user(request);page(limit,0);
    if(!before.isEmpty())Input.uuid(before);
    if(!Set.of("ALL","AVAILABLE","LOCKED","USED","EXPIRED").contains(state))throw new Fault(400,"INVALID_COUPON_STATE");
    long now=store.now();
    var rows=store.db.queryForList("""
        SELECT u.id AS userCouponId,u.campaign_id AS campaignId,
          CASE WHEN u.state='AVAILABLE' AND t.valid_until_ms<=? THEN 'EXPIRED' ELSE u.state END AS state,
          u.locked_order_id AS orderId,u.order_kind AS orderKind,t.title,t.kind,t.scope_kind AS scopeKind,
          t.face_fen AS faceFen,t.threshold_fen AS thresholdFen,t.valid_from_ms AS validFromMs,
          t.valid_until_ms AS validUntilMs,t.allow_seckill AS allowSeckill,u.created_at_ms AS createdAtMs
        FROM user_coupons u JOIN coupon_campaigns c ON c.id=u.campaign_id
        JOIN coupon_templates t ON t.id=c.template_id
        WHERE u.user_id=? AND (?='' OR u.id<?)
        HAVING (?='ALL' OR state=?) ORDER BY userCouponId DESC LIMIT ?
        """,now,owner,before,before,state,state,limit+1);
    boolean more=rows.size()>limit;if(more)rows=rows.subList(0,limit);
    Map<String,Object> out=new LinkedHashMap<>();out.put("items",rows.stream().map(Store::wire).toList());
    out.put("nextBefore",more?rows.get(rows.size()-1).get("userCouponId"):null);return out;
  }
}
