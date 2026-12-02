package com.seckillmall.order.business;

import java.util.*;

/** 真实MySQL全量排名：最优券刻意放在第二页，面额更大的券仅适用部分商品。 */
final class CouponRecommendationProbe {
  static void run(Store store){
    long now=store.now();String winner="00000000-"+UUID.randomUUID().toString().substring(9);
    long user=store.insert("INSERT INTO users(username,password_hash,created_at_ms) VALUES(?,'not-a-login-hash',?)","recommend_"+UUID.randomUUID().toString().replace("-",""),now);
    long goods=store.insert("INSERT INTO goods(title,description,enabled) VALUES('recommend fixture','fixture',1)");
    long sku=store.insert("INSERT INTO skus(goods_id,price_fen,category,unallocated_stock) VALUES(?,500,'RUN',1)",goods);
    long otherGoods=store.insert("INSERT INTO goods(title,description,enabled) VALUES('recommend other','fixture',1)");
    long otherSku=store.insert("INSERT INTO skus(goods_id,price_fen,category,unallocated_stock) VALUES(?,1000,'BASKETBALL',1)",otherGoods);
    store.transaction(()->{
      long all=store.insert("INSERT INTO coupon_templates(title,kind,threshold_fen,face_fen,scope_kind,valid_from_ms,valid_until_ms,created_by,created_at_ms) VALUES('global winner','AMOUNT',0,1000,'ALL',?,?,1,?)",now-1000,now+3600000,now);
      long scoped=store.insert("INSERT INTO coupon_templates(title,kind,threshold_fen,face_fen,scope_kind,valid_from_ms,valid_until_ms,created_by,created_at_ms) VALUES('large but scoped','AMOUNT',0,100000,'GOODS',?,?,1,?)",now-1000,now+3600000,now);
      store.db.update("INSERT INTO coupon_scopes(template_id,target) VALUES(?,?)",scoped,Long.toString(goods));
      for(int i=0;i<52;i++){
        long campaign=store.insert("INSERT INTO coupon_campaigns(template_id,mode,state,total_count,issued_count,claim_from_ms,claim_until_ms,created_by,created_at_ms) VALUES(?,'PUBLIC','ACTIVE',1,1,?,?,1,?)",i==0?all:scoped,now-1000,now+3600000,now);
        String request=UUID.randomUUID().toString(),coupon=i==0?winner:"1"+UUID.randomUUID().toString().substring(1);
        store.db.update("INSERT INTO coupon_claims(request_id,campaign_id,user_id,state,created_at_ms,updated_at_ms) VALUES(?,?,?,'SUCCEEDED',?,?)",request,campaign,user,now,now);
        store.db.update("INSERT INTO user_coupons(id,campaign_id,user_id,claim_request_id,created_at_ms) VALUES(?,?,?,?,?)",coupon,campaign,user,request,now);
      }
      return null;
    });
    var lines=List.<Map<String,Object>>of(Map.of("id",sku,"goods_id",goods,"category","RUN","price_fen",500L),Map.of("id",otherSku,"goods_id",otherGoods,"category","BASKETBALL","price_fen",1000L));
    var service=new CouponQuote(store);var options=service.options(user,lines,Map.of(sku,1L,otherSku,1L),"");
    var recommended=(Map<?,?>)options.get("recommended");
    if(recommended==null||!winner.equals(recommended.get("userCouponId"))||!"1000".equals(recommended.get("discountFen")))throw new AssertionError("GLOBAL_EFFECTIVE_DISCOUNT_RANKING");
    if(((List<?>)options.get("items")).stream().anyMatch(x->winner.equals(((Map<?,?>)x).get("userCouponId"))))throw new AssertionError("WINNER_MUST_BE_OUTSIDE_FIRST_PAGE");
    if(service.recommend(user,"SECKILL",lines,Map.of(sku,1L,otherSku,1L))!=null)throw new AssertionError("RECOMMENDATION_MUST_RESPECT_SECKILL_OPT_IN");
    var tiny=List.<Map<String,Object>>of(Map.of("id",sku,"goods_id",goods,"price_fen",1L));
    if(service.recommend(user,"SHOP",tiny,Map.of(sku,1L))!=null)throw new AssertionError("NO_ZERO_BENEFIT_RECOMMENDATION");
  }
}
