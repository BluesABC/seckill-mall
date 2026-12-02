package com.seckillmall.order.business;

import java.util.*;

/** 秒杀以活动价而非SKU日常价计算优惠；预览和异步建单共享规则。 */
final class SeckillCoupon {
  static Map<String,Object> line(Store store,long activity,long sku){
    var line=store.one("SELECT s.id,s.goods_id,s.category,a.price_fen FROM skus s JOIN activity_stock a ON a.sku_id=s.id WHERE a.activity_id=? AND a.sku_id=?",activity,sku);
    if(line==null)throw new Fault(404,"UNKNOWN_ACTIVITY");
    return line;
  }
  static CouponQuote.Result quote(Store store,long user,long activity,long sku,String coupon){
    return new CouponQuote(store).evaluate(user,coupon,"SECKILL",List.of(line(store,activity,sku)),Map.of(sku,1L));
  }
}
