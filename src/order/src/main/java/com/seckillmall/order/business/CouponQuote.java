package com.seckillmall.order.business;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.*;

/** 后端商品快照与券规则匹配；预览及建单共用，不接受客户端适用标记或金额。 */
public final class CouponQuote {
  private final Store store;
  public CouponQuote(Store store){this.store=store;}
  public record Result(CouponPricing.Quote amounts,String snapshot,String quoteHash) {}
  /** 按本人券游标分页提供可用性，不把数据库故障伪装成券不可用。 */
  public Map<String,Object> options(long user,List<Map<String,Object>> skus,Map<Long,Long> quantities,String before){
    return options(user,"SHOP",skus,quantities,before);
  }
  /** 秒杀与普通结算共用分页及不可用原因，但不能隐式以普通商品规则放行秒杀。 */
  public Map<String,Object> options(long user,String kind,List<Map<String,Object>> skus,Map<Long,Long> quantities,String before){
    if(!Set.of("SHOP","SECKILL").contains(kind))throw new Fault(400,"INVALID_ORDER_KIND");
    if(!before.isEmpty())Input.uuid(before);
    var rows=store.db.queryForList("""
        SELECT u.id,t.title FROM user_coupons u JOIN coupon_campaigns c ON c.id=u.campaign_id
        JOIN coupon_templates t ON t.id=c.template_id
        WHERE u.user_id=? AND u.state IN ('AVAILABLE','LOCKED','EXPIRED') AND (?='' OR u.id<?)
        ORDER BY u.id DESC LIMIT 51
        """,user,before,before);
    boolean more=rows.size()>50;if(more)rows=rows.subList(0,50);
    List<Map<String,Object>> items=new ArrayList<>();
    for(var row:rows){
      String id=row.get("id").toString();Map<String,Object> item=new LinkedHashMap<>();
      item.put("userCouponId",id);item.put("title",row.get("title"));
      try{
        var result=evaluate(user,id,kind,skus,quantities);
        item.put("available",true);item.put("discountFen",Long.toString(result.amounts().discountFen()));
        item.put("payableAmountFen",Long.toString(result.amounts().payableAmountFen()));item.put("quoteHash",result.quoteHash());
      }catch(Fault reason){item.put("available",false);item.put("reasonCode",reason.code);}
      items.add(item);
    }
    Map<String,Object> out=new LinkedHashMap<>();out.put("items",items);
    out.put("nextBefore",more?rows.get(rows.size()-1).get("id"):null);
    if(before.isEmpty())out.put("recommended",recommend(user,kind,skus,quantities));
    return out;
  }

  /** 全部本人有效券按实际可减金额排名，避免只比较钱包第一页或对每张券逐次查库。 */
  public Map<String,Object> recommend(long user,String kind,List<Map<String,Object>> skus,Map<Long,Long> quantities){
    if(!Set.of("SHOP","SECKILL").contains(kind))throw new Fault(400,"INVALID_ORDER_KIND");
    long total=evaluate(user,"",kind,skus,quantities).amounts().goodsAmountFen();
    if(total<=1||skus.isEmpty())return null;
    StringJoiner lines=new StringJoiner(" UNION ALL ");List<Object> parameters=new ArrayList<>();
    for(var sku:skus){
      lines.add("SELECT ? AS goods_id,? AS category,? AS amount_fen");
      parameters.add(sku.get("goods_id"));parameters.add(Objects.toString(sku.get("category"),""));
      parameters.add(Math.multiplyExact(Store.number(sku,"price_fen"),quantities.get(Store.number(sku,"id"))));
    }
    long now=store.now();Collections.addAll(parameters,user,now,now,kind,total-1);
    // 范围按字节精确匹配，与Java Set一致；避免连接排序规则不同或大小写折叠造成误推荐。
    var winner=store.one("""
        WITH candidates AS (
          SELECT u.id,t.title,t.threshold_fen,t.face_fen,t.valid_until_ms,
            SUM(CASE WHEN t.scope_kind='ALL' OR EXISTS (
              SELECT 1 FROM coupon_scopes sc WHERE sc.template_id=t.id AND
              CAST(sc.target AS BINARY)=CAST(CASE WHEN t.scope_kind='GOODS' THEN CAST(basket_lines.goods_id AS CHAR) ELSE basket_lines.category END AS BINARY)
            ) THEN basket_lines.amount_fen ELSE 0 END) AS eligible_amount
          FROM user_coupons u JOIN coupon_campaigns c ON c.id=u.campaign_id
          JOIN coupon_templates t ON t.id=c.template_id CROSS JOIN (
        """+lines+"""
          ) basket_lines WHERE u.user_id=? AND u.state='AVAILABLE'
            AND t.valid_from_ms<=? AND t.valid_until_ms>?
            AND (?<>'SECKILL' OR t.allow_seckill=1)
          GROUP BY u.id,t.title,t.threshold_fen,t.face_fen,t.valid_until_ms
          HAVING eligible_amount>0 AND eligible_amount>=t.threshold_fen
        ) SELECT id,title,LEAST(face_fen,eligible_amount,?) AS discount_fen FROM candidates
        ORDER BY discount_fen DESC,valid_until_ms ASC,id ASC LIMIT 1
        """,parameters.toArray());
    if(winner==null)return null;
    String id=winner.get("id").toString();
    try{
      var result=evaluate(user,id,kind,skus,quantities);
      return Map.of("userCouponId",id,"title",winner.get("title"),"available",true,
          "discountFen",Long.toString(result.amounts().discountFen()),"payableAmountFen",Long.toString(result.amounts().payableAmountFen()),"quoteHash",result.quoteHash());
    }catch(Fault changed){
      // 排名后券可能已被另一订单锁定；不返回过期推荐，最终建单仍再次检查。
      if(changed.code.startsWith("COUPON_"))return null;
      throw changed;
    }
  }
  public Result evaluate(long user,String coupon,String kind,List<Map<String,Object>> skus,Map<Long,Long> quantities){
    Map<String,Object> rule=null;Set<String> targets=new HashSet<>();
    if(!coupon.isEmpty()){
      rule=store.one("SELECT u.state,t.* FROM user_coupons u JOIN coupon_campaigns c ON c.id=u.campaign_id JOIN coupon_templates t ON t.id=c.template_id WHERE u.id=? AND u.user_id=?",Input.uuid(coupon),user);
      if(rule==null)throw new Fault(404,"COUPON_NOT_FOUND");
      if(!"AVAILABLE".equals(rule.get("state")))throw new Fault(409,"COUPON_NOT_AVAILABLE");
      long now=store.now();if(now<Store.number(rule,"valid_from_ms")||now>=Store.number(rule,"valid_until_ms"))throw new Fault(409,"COUPON_NOT_VALID_NOW");
      if("SECKILL".equals(kind)&&!Store.flag(rule,"allow_seckill"))throw new Fault(409,"COUPON_SECKILL_DISABLED");
      for(var row:store.db.queryForList("SELECT target FROM coupon_scopes WHERE template_id=?",rule.get("id")))targets.add(row.get("target").toString());
    }
    List<CouponPricing.Line> lines=new ArrayList<>();TreeMap<Long,String> signature=new TreeMap<>();long total=0;
    try{
      for(var sku:skus){
        long id=Store.number(sku,"id"),price=Store.number(sku,"price_fen"),quantity=quantities.get(id),amount=Math.multiplyExact(price,quantity);
        total=Math.addExact(total,amount);
        boolean eligible=rule!=null&&("ALL".equals(rule.get("scope_kind"))||targets.contains("GOODS".equals(rule.get("scope_kind"))?sku.get("goods_id").toString():Objects.toString(sku.get("category"),"")));
        lines.add(new CouponPricing.Line(id,amount,eligible));signature.put(id,price+":"+quantity);
      }
    }catch(ArithmeticException error){throw new Fault(400,"AMOUNT_OVERFLOW");}
    CouponPricing.Quote quote;
    String snapshot=null;
    if(rule==null){
      Map<Long,Long> allocation=new LinkedHashMap<>();for(var line:lines)allocation.put(line.skuId(),0L);
      quote=new CouponPricing.Quote(total,0,0,total,Collections.unmodifiableMap(allocation));
    }else{
      quote=CouponPricing.quote(lines,Store.number(rule,"threshold_fen"),Store.number(rule,"face_fen"));
      Map<String,Object> frozen=new LinkedHashMap<>();
      for(String field:List.of("id","rule_version","title","kind","threshold_fen","face_fen","scope_kind","allow_seckill","valid_from_ms","valid_until_ms"))frozen.put(field,rule.get(field));
      frozen.put("scopeTargets",new TreeSet<>(targets));
      try{snapshot=new ObjectMapper().writeValueAsString(frozen);}catch(Exception error){throw new IllegalStateException("COUPON_SNAPSHOT_INVALID");}
    }
    String hash=Cache.hash(signature+":"+coupon+":"+Objects.toString(snapshot,"")+":"+quote.discountFen());
    return new Result(quote,snapshot,hash);
  }
}
