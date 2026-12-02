package com.seckillmall.order.business;

import java.util.*;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class CouponIssuanceTest {
  @Test void priorRequestDoesNotTouchCampaignQuota() {
    JdbcTemplate db=mock(JdbcTemplate.class);
    Store store=spy(new Store(db,null));
    doAnswer(call->((java.util.function.Supplier<?>)call.getArgument(0)).get()).when(store).transaction(any());
    String id=UUID.randomUUID().toString();
    doReturn(Map.of("id",1L,"enabled",true)).when(store).one("SELECT id,enabled FROM users WHERE id=? FOR UPDATE",1L);
    doReturn(Map.of("request_id",id,"user_id",1L,"campaign_id",2L,"state","SUCCEEDED")).when(store).one("SELECT * FROM coupon_claims WHERE request_id=?",id);
    doReturn(Map.of("id","existing-coupon")).when(store).one("SELECT id FROM user_coupons WHERE claim_request_id=? AND user_id=?",id,1L);
    var result=new CouponIssuance(store).issue(1,2,id,CouponIssuance.Channel.PUBLIC);
    assertEquals("existing-coupon",result.get("userCouponId"));verifyNoInteractions(db);
    var error=assertThrows(Fault.class,()->new CouponIssuance(store).issue(1,3,id,CouponIssuance.Channel.PUBLIC));
    assertEquals("IDEMPOTENCY_CONFLICT",error.code);verifyNoInteractions(db);
  }
}
