package com.seckillmall.order.business;

import java.util.*;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class CouponLifecycleTest {
  private static final String COUPON="11111111-1111-1111-1111-111111111111";
  private static final String ORDER="22222222-2222-2222-2222-222222222222";
  @Test void lockRechecksTimeAfterWaitingForUserCouponLock(){
    JdbcTemplate db=mock(JdbcTemplate.class);Store store=spy(new Store(db,null));
    doReturn(Map.of("state","AVAILABLE","lock_version",0L,"campaign_id",1L)).when(store).one("SELECT * FROM user_coupons WHERE id=? AND user_id=? FOR UPDATE",COUPON,7L);
    doReturn(100L).when(store).now();
    doReturn(Map.of("valid_from_ms",1L,"valid_until_ms",100L,"allow_seckill",false)).when(store).one(contains("t.valid_from_ms"),eq(1L));
    Fault fault=assertThrows(Fault.class,()->new CouponLifecycle(store).lock(7,COUPON,"SHOP",ORDER));
    assertEquals("COUPON_NOT_VALID_NOW",fault.code);verifyNoInteractions(db);
  }
  @Test void lateCloseDoesNotReleaseCouponBoundToNewOrder(){
    JdbcTemplate db=mock(JdbcTemplate.class);Store store=spy(new Store(db,null));
    doReturn(Map.of("user_coupon_id",COUPON,"status","CLOSED")).when(store).one("SELECT user_coupon_id,status FROM shop_orders WHERE id=?",ORDER);
    doReturn(Map.of("state","LOCKED","locked_order_id","33333333-3333-3333-3333-333333333333","order_kind","SHOP")).when(store).one(contains("SELECT u.*,t.valid_until_ms"),eq(COUPON));
    new CouponLifecycle(store).releaseForOrder("SHOP",ORDER);verifyNoInteractions(db);
  }
  @Test void refundDoesNotReturnUsedCoupon(){
    JdbcTemplate db=mock(JdbcTemplate.class);Store store=spy(new Store(db,null));
    doReturn(Map.of("user_coupon_id",COUPON,"status","REFUNDED")).when(store).one("SELECT user_coupon_id,status FROM shop_orders WHERE id=?",ORDER);
    new CouponLifecycle(store).releaseForOrder("SHOP",ORDER);verifyNoInteractions(db);
    verify(store,never()).one(contains("FROM user_coupons"),any());
  }
}
