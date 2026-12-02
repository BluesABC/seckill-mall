package com.seckillmall.order.business;

import jakarta.servlet.http.HttpServletRequest;
import java.util.*;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

/** 管理读接口验证权限、游标边界及超过JS精确范围的ID传输。 */
class CouponAdminApiTest {
  @Test void nonAdminCannotReadMarketingConfiguration(){
    JdbcTemplate db=mock(JdbcTemplate.class);Sessions sessions=mock(Sessions.class);
    HttpServletRequest request=mock(HttpServletRequest.class);
    when(sessions.auth(null)).thenReturn(new Sessions.Identity(7,"USER"));
    var api=new CouponAdminApi(new Store(db,null),sessions);
    assertEquals(403,assertThrows(Fault.class,()->api.templates(20,null,request)).status);
    assertEquals(403,assertThrows(Fault.class,()->api.campaigns(20,null,request)).status);
    verifyNoInteractions(db);
  }

  @Test void pageUsesLookaheadAndPreservesLargeIds(){
    JdbcTemplate db=mock(JdbcTemplate.class);Sessions sessions=mock(Sessions.class);
    HttpServletRequest request=mock(HttpServletRequest.class);
    when(sessions.auth(null)).thenReturn(new Sessions.Identity(1,"ADMIN"));
    long id=9007199254740993L;
    when(db.queryForList(anyString(),eq(Long.MAX_VALUE),eq(2)))
      .thenReturn(List.of(Map.of("id",id,"face_fen",500L),Map.of("id",id-1)));
    var api=new CouponAdminApi(new Store(db,null),sessions);
    var page=(Map<?,?>)api.templates(1,null,request);
    assertEquals(Long.toString(id),page.get("nextBefore"));
    var item=(Map<?,?>)((List<?>)page.get("items")).getFirst();
    assertEquals(Long.toString(id),item.get("id"));assertEquals("500",item.get("face_fen"));
    assertThrows(Fault.class,()->api.templates(101,null,request));
    assertThrows(Fault.class,()->api.campaigns(20,"invalid",request));
  }
}
