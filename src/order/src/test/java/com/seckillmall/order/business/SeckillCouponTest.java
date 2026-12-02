package com.seckillmall.order.business;

import java.util.*;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

/** 秒杀优惠以活动价计算，规则未显式允许时拒绝叠券。 */
class SeckillCouponTest {
  @Test void activityPriceAndExplicitOptInAreRequired(){
    JdbcTemplate db=mock(JdbcTemplate.class);Store store=spy(new Store(db,null));
    String coupon="11111111-1111-1111-1111-111111111111";
    Map<String,Object> rule=new HashMap<>();
    rule.put("id",3L);rule.put("state","AVAILABLE");rule.put("valid_from_ms",1L);
    rule.put("valid_until_ms",1000L);rule.put("scope_kind","ALL");
    rule.put("threshold_fen",0L);rule.put("face_fen",100L);rule.put("allow_seckill",false);
    doReturn(10L).when(store).now();
    doReturn(Map.of("id",9L,"goods_id",8L,"category","RUN","price_fen",500L))
      .when(store).one(contains("a.price_fen"),eq(2L),eq(9L));
    doReturn(rule).when(store).one(contains("SELECT u.state,t.*"),eq(coupon),eq(7L));
    assertEquals("COUPON_SECKILL_DISABLED",assertThrows(Fault.class,()->SeckillCoupon.quote(store,7,2,9,coupon)).code);
    when(db.queryForList(contains("WHERE u.user_id=?"),eq(7L),eq(""),eq("")))
      .thenReturn(List.of(Map.of("id",coupon,"title","fixture")));
    var options=new CouponQuote(store).options(7,"SECKILL",List.of(SeckillCoupon.line(store,2,9)),Map.of(9L,1L),"");
    var option=(Map<?,?>)((List<?>)options.get("items")).getFirst();
    assertEquals(false,option.get("available"));assertEquals("COUPON_SECKILL_DISABLED",option.get("reasonCode"));
    rule.put("allow_seckill",true);
    var quote=SeckillCoupon.quote(store,7,2,9,coupon);
    assertEquals(500,quote.amounts().goodsAmountFen());
    assertEquals(400,quote.amounts().payableAmountFen());
    assertEquals(500,SeckillCoupon.quote(store,7,2,9,"").amounts().payableAmountFen());
  }
}
