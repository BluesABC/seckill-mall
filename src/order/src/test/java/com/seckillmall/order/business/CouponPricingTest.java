package com.seckillmall.order.business;

import java.util.*;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class CouponPricingTest {
  @Test void scopeAndThresholdUseOnlyEligibleItems() {
    var lines = List.of(new CouponPricing.Line(1, 10000, false), new CouponPricing.Line(2, 50000, true));
    var q = CouponPricing.quote(lines, 50000, 5000);
    assertEquals(60000, q.goodsAmountFen()); assertEquals(55000, q.payableAmountFen());
    assertEquals(0L, q.allocations().get(1L)); assertEquals(5000L, q.allocations().get(2L));
    assertThrows(Fault.class, () -> CouponPricing.quote(lines, 50001, 5000));
  }
  @Test void minimumPayAndStableRemainder() {
    var lines = List.of(new CouponPricing.Line(3, 1, true),new CouponPricing.Line(1, 1, true),new CouponPricing.Line(2, 1, true));
    var q = CouponPricing.quote(lines, 0, 99);
    assertEquals(1, q.payableAmountFen()); assertEquals(Map.of(1L,1L,2L,1L,3L,0L),q.allocations());
    assertEquals(0, CouponPricing.quote(List.of(new CouponPricing.Line(1,1,true)),0,50).discountFen());
  }
  @Test void rejectsInvalidInputAndOverflow() {
    assertThrows(Fault.class, () -> CouponPricing.quote(List.of(new CouponPricing.Line(1,Long.MAX_VALUE,true),new CouponPricing.Line(2,1,true)),0,1));
    assertThrows(Fault.class, () -> CouponPricing.quote(List.of(new CouponPricing.Line(1,10,true),new CouponPricing.Line(1,20,true)),0,1));
    assertThrows(Fault.class, () -> CouponPricing.quote(List.of(new CouponPricing.Line(1,10,false)),0,1));
    assertThrows(Fault.class, () -> CouponPricing.quote(List.of(),0,1));
  }
  @Test void randomizedAllocationConservesMoneyAndIsOrderIndependent() {
    Random random = new Random(37);
    for (int run=0;run<1000;run++) {
      List<CouponPricing.Line> lines = new ArrayList<>();
      for (int i=1;i<=1+random.nextInt(20);i++) lines.add(new CouponPricing.Line(i,1+random.nextInt(100000),true));
      long face = 1+random.nextInt(1000000);
      var q=CouponPricing.quote(lines,0,face);
      assertEquals(q.discountFen(),q.allocations().values().stream().mapToLong(Long::longValue).sum());
      assertEquals(q.goodsAmountFen(),q.discountFen()+q.payableAmountFen());
      assertTrue(q.payableAmountFen()>=1);
      for(var line:lines) assertTrue(q.allocations().get(line.skuId())<=line.amountFen());
      Collections.shuffle(lines,random);assertEquals(q,CouponPricing.quote(lines,0,face));
    }
  }
}
