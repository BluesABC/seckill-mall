package com.seckillmall.order.business;

import com.fasterxml.jackson.databind.JsonNode;
import jakarta.servlet.http.HttpServletRequest;
import java.util.*;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.web.bind.annotation.*;

/** 优惠券规则和活动管理；模板创建后不可原地修改，变更创建新模板。 */
@RestController
@ConditionalOnProperty(name="mall.business-enabled",havingValue="true")
public class CouponAdminApi {
  private final Store store;private final Sessions sessions;
  public CouponAdminApi(Store store,Sessions sessions){this.store=store;this.sessions=sessions;}
  private long admin(HttpServletRequest request){var i=sessions.auth(request.getHeader("Authorization"));i.admin();return i.userId();}
  static long amount(JsonNode body,String key){
    String value=Input.text(body,key,1,19);
    if("0".equals(value))return 0;
    return Input.id(value);
  }
  static String choice(JsonNode body,String key,Set<String> values){
    String value=Input.text(body,key,1,30);if(!values.contains(value))throw new Fault(400,"INVALID_ARGUMENT");return value;
  }

  /** 管理列表使用稳定ID游标；金额及BIGINT均以字符串返回，避免浏览器精度丢失。 */
  @GetMapping("/api/admin/coupon-templates")
  public Object templates(@RequestParam(defaultValue="20") int limit,
      @RequestParam(required=false) String before,HttpServletRequest request){
    admin(request);return page("coupon_templates",limit,before);
  }

  @GetMapping("/api/admin/coupon-campaigns")
  public Object campaigns(@RequestParam(defaultValue="20") int limit,
      @RequestParam(required=false) String before,HttpServletRequest request){
    admin(request);return page("coupon_campaigns",limit,before);
  }

  private Object page(String table,int limit,String before){
    if(limit<1||limit>100)throw new Fault(400,"INVALID_ARGUMENT");
    long cursor=before==null?Long.MAX_VALUE:Input.id(before);
    // table仅来自上方固定调用点，不接受客户端表名或排序表达式。
    var rows=store.db.queryForList("SELECT * FROM "+table+" WHERE id<? ORDER BY id DESC LIMIT ?",cursor,limit+1);
    boolean more=rows.size()>limit;
    var items=rows.subList(0,Math.min(limit,rows.size())).stream().map(CouponAdminApi::publicRow).toList();
    return Map.of("items",items,"nextBefore",more?rows.get(limit-1).get("id").toString():"");
  }

  @GetMapping("/api/admin/coupon-templates/{id}")
  public Object template(@PathVariable String id,HttpServletRequest request){
    admin(request);long template=Input.id(id);
    var row=store.one("SELECT * FROM coupon_templates WHERE id=?",template);
    if(row==null)throw new Fault(404,"TEMPLATE_NOT_FOUND");
    var result=publicRow(row);
    result.put("scopeTargets",store.db.queryForList("SELECT target FROM coupon_scopes WHERE template_id=? ORDER BY target",String.class,template));
    return result;
  }

  private static Map<String,Object> publicRow(Map<String,Object> row){
    Map<String,Object> result=new LinkedHashMap<>();
    row.forEach((key,value)->result.put(key,value instanceof Number?value.toString():value));
    return result;
  }

  @PostMapping("/api/admin/coupon-issue-batches")
  public Object issueBatch(@RequestBody JsonNode body,HttpServletRequest request){
    long actor=admin(request);Input.fields(body,"batchId","campaignId","reason","userIds");
    var users=body.get("userIds");if(!users.isArray()||users.isEmpty()||users.size()>100)throw new Fault(400,"INVALID_COUPON_BATCH");
    List<Long> ids=new ArrayList<>();
    for(JsonNode value:users){if(!value.isTextual())throw new Fault(400,"INVALID_ARGUMENT");ids.add(Input.id(value.textValue()));}
    return new CouponBatches(store).create(actor,Input.uuid(Input.text(body,"batchId",36,36)),Input.id(body,"campaignId"),Input.text(body,"reason",1,300),ids);
  }
  @GetMapping("/api/admin/coupon-issue-batches/{id}")
  public Object batch(@PathVariable String id,HttpServletRequest request){admin(request);return new CouponBatches(store).get(id);}
  @PostMapping("/api/admin/coupon-issue-batches/{id}/retry")
  public Object retryBatch(@PathVariable String id,HttpServletRequest request){admin(request);return new CouponBatches(store).process(id);}

  @PostMapping("/api/admin/coupon-templates")
  public Object createTemplate(@RequestBody JsonNode body,HttpServletRequest request){
    long actor=admin(request);
    Input.fields(body,"title","kind","thresholdFen","faceFen","scopeKind","scopeTargets","allowSeckill","validFromMs","validUntilMs");
    String title=Input.text(body,"title",1,100).strip();if(title.isEmpty())throw new Fault(400,"INVALID_ARGUMENT");
    String kind=choice(body,"kind",Set.of("AMOUNT","THRESHOLD"));
    String scope=choice(body,"scopeKind",Set.of("ALL","GOODS","CATEGORY"));
    long threshold=amount(body,"thresholdFen"),face=Input.id(body,"faceFen"),from=Input.id(body,"validFromMs"),until=Input.id(body,"validUntilMs");
    if(until<=from||("AMOUNT".equals(kind)&&threshold!=0)||("THRESHOLD".equals(kind)&&threshold==0)||!body.get("allowSeckill").isBoolean())throw new Fault(400,"INVALID_COUPON_RULE");
    JsonNode targets=body.get("scopeTargets");if(!targets.isArray()||targets.size()>100)throw new Fault(400,"INVALID_COUPON_SCOPE");
    SortedSet<String> unique=new TreeSet<>();
    for(JsonNode target:targets){
      if(!target.isTextual()||target.textValue().isBlank()||target.textValue().length()>200||!unique.add(target.textValue()))throw new Fault(400,"INVALID_COUPON_SCOPE");
      if("GOODS".equals(scope))Input.id(target.textValue());
    }
    if("ALL".equals(scope)?!unique.isEmpty():unique.isEmpty())throw new Fault(400,"INVALID_COUPON_SCOPE");
    return store.transaction(()->{
      for(String target:unique){
        var row="GOODS".equals(scope)?store.one("SELECT id FROM goods WHERE id=?",Input.id(target)):store.one("SELECT id FROM skus WHERE category=? LIMIT 1",target);
        if(row==null)throw new Fault(400,"COUPON_SCOPE_NOT_FOUND");
      }
      long id=store.insert("INSERT INTO coupon_templates(title,kind,threshold_fen,face_fen,scope_kind,allow_seckill,valid_from_ms,valid_until_ms,created_by,created_at_ms) VALUES(?,?,?,?,?,?,?,?,?,?)",title,kind,threshold,face,scope,body.get("allowSeckill").booleanValue(),from,until,actor,store.now());
      for(String target:unique)store.db.update("INSERT INTO coupon_scopes(template_id,target) VALUES(?,?)",id,target);
      return Map.of("templateId",Long.toString(id),"ruleVersion","1");
    });
  }

  @PostMapping("/api/admin/coupon-campaigns")
  public Object createCampaign(@RequestBody JsonNode body,HttpServletRequest request){
    long actor=admin(request);Input.fields(body,"templateId","mode","totalCount","claimFromMs","claimUntilMs");
    long template=Input.id(body,"templateId"),from=Input.id(body,"claimFromMs"),until=Input.id(body,"claimUntilMs");
    int count=Input.stock(body,"totalCount");String mode=choice(body,"mode",Set.of("PUBLIC","FLASH","DIRECT"));
    if(from>=until)throw new Fault(400,"INVALID_CAMPAIGN_WINDOW");
    return store.transaction(()->{
      var rule=store.one("SELECT * FROM coupon_templates WHERE id=?",template);
      if(rule==null)throw new Fault(404,"TEMPLATE_NOT_FOUND");
      if(until>Store.number(rule,"valid_until_ms")||until<=store.now())throw new Fault(400,"INVALID_CAMPAIGN_WINDOW");
      long id=store.insert("INSERT INTO coupon_campaigns(template_id,mode,total_count,claim_from_ms,claim_until_ms,created_by,created_at_ms) VALUES(?,?,?,?,?,?,?)",template,mode,count,from,until,actor,store.now());
      return Map.of("campaignId",Long.toString(id),"state","DRAFT");
    });
  }

  /** 活动只允许草稿发布或停止，不重置库存、不修改已发用户券。 */
  @PostMapping("/api/admin/coupon-campaigns/{id}/state")
  public Object state(@PathVariable String id,@RequestBody JsonNode body,HttpServletRequest request){
    admin(request);Input.fields(body,"state");long campaign=Input.id(id);
    String target=choice(body,"state",Set.of("ACTIVE","STOPPED"));
    return store.transaction(()->{
      var row=store.one("SELECT * FROM coupon_campaigns WHERE id=? FOR UPDATE",campaign);
      if(row==null)throw new Fault(404,"CAMPAIGN_NOT_FOUND");
      if("FLASH".equals(row.get("mode")))throw new Fault(409,"USE_FLASH_CONTROL");
      String current=row.get("state").toString();
      if(target.equals(current))return Map.of("campaignId",id,"state",target);
      if("ACTIVE".equals(target)&&(!"DRAFT".equals(current)||store.now()>=Store.number(row,"claim_until_ms")))throw new Fault(409,"CAMPAIGN_STATE_CONFLICT");
      if("STOPPED".equals(target)&&!Set.of("DRAFT","ACTIVE").contains(current))throw new Fault(409,"CAMPAIGN_STATE_CONFLICT");
      store.db.update("UPDATE coupon_campaigns SET state=? WHERE id=?",target,campaign);
      return Map.of("campaignId",id,"state",target);
    });
  }
}
