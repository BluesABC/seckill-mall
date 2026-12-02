package com.seckillmall.order.business;

import java.util.*;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class CouponQuoteTest {
  @Test void goodsScopeUsesOnlyEligibleAmountAndChangesHashOnPriceChange(){
    JdbcTemplate db=mock(JdbcTemplate.class);Store store=spy(new Store(db,null));
    String coupon="11111111-1111-1111-1111-111111111111";
    Map<String,Object> rule=new HashMap<>();rule.put("id",3L);rule.put("state","AVAILABLE");rule.put("valid_from_ms",1L);rule.put("valid_until_ms",1000L);rule.put("scope_kind","GOODS");rule.put("threshold_fen",500L);rule.put("face_fen",100L);rule.put("rule_version",1);
    doReturn(rule).when(store).one(contains("SELECT u.state,t.*"),eq(coupon),eq(7L));doReturn(10L).when(store).now();
    when(db.queryForList("SELECT target FROM coupon_scopes WHERE template_id=?",3L)).thenReturn(List.of(Map.of("target","8")));
    List<Map<String,Object>> skus=List.of(Map.of("id",1L,"goods_id",8L,"price_fen",500L),Map.of("id",2L,"goods_id",9L,"price_fen",900L));
    var service=new CouponQuote(store);var q=service.evaluate(7,coupon,"SHOP",skus,Map.of(1L,1L,2L,1L));
    assertEquals(500,q.amounts().eligibleAmountFen());assertEquals(1300,q.amounts().payableAmountFen());assertEquals(0L,q.amounts().allocations().get(2L));
    var changed=service.evaluate(7,coupon,"SHOP",skus,Map.of(1L,2L,2L,1L));assertNotEquals(q.quoteHash(),changed.quoteHash());
    rule.put("state","LOCKED");assertEquals("COUPON_NOT_AVAILABLE",assertThrows(Fault.class,()->service.evaluate(7,coupon,"SHOP",skus,Map.of(1L,1L,2L,1L))).code);
  }
}
