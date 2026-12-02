package com.seckillmall.order.business;

import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.http.HttpServletRequest;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class CouponApiTest {
  @Test void claimRejectsUserIdentityInBodyBeforeDatabaseWrites() throws Exception {
    Store store=new Store(mock(JdbcTemplate.class),null);Sessions sessions=mock(Sessions.class);
    HttpServletRequest request=mock(HttpServletRequest.class);
    when(request.getHeader("Authorization")).thenReturn("authenticated");
    when(sessions.auth("authenticated")).thenReturn(new Sessions.Identity(7,"USER"));
    var body=new ObjectMapper().readTree("{\"requestId\":\"12345678-1234-1234-1234-123456789abc\",\"userId\":\"8\"}");
    assertThrows(Fault.class,()->new CouponApi(store,sessions).claim("1",body,request));
    verifyNoInteractions(store.db);
  }
  @Test void resultQueryUsesAuthenticatedOwnerAndHidesForeignRequest() {
    Store store=mock(Store.class);Sessions sessions=mock(Sessions.class);HttpServletRequest request=mock(HttpServletRequest.class);
    when(sessions.auth(null)).thenReturn(new Sessions.Identity(7,"USER"));
    String id="12345678-1234-1234-1234-123456789abc";
    doReturn(null).when(store).one(anyString(),eq(id),eq(7L));
    var failure=assertThrows(Fault.class,()->new CouponApi(store,sessions).claimResult(id,request));
    assertEquals(404,failure.status);
    verify(store).one(contains("c.user_id=?"),eq(id),eq(7L));
  }
}
