package com.seckillmall.order.business;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class CouponReservedEventTest {
  private ObjectNode event(){
    var value=new ObjectMapper().createObjectNode();String id=UUID.randomUUID().toString();
    value.put("schemaVersion",1).put("eventType","COUPON_RESERVED").put("eventId",id).put("reservationId",id).put("requestId",UUID.randomUUID().toString()).put("userId","7").put("campaignId","1").put("ruleVersion","1").put("epoch",UUID.randomUUID().toString()).put("createdAtMs","1796000000000");return value;
  }
  @Test void parsesAuthoritativeIdentifiers(){var parsed=CouponReservedEvent.parse(event());assertEquals(7,parsed.userId());assertEquals(1,parsed.ruleVersion());}
  @Test void rejectsPrivilegeAmountAndMismatchedIdentityFields(){
    var withAmount=event().put("faceFen","1000000");assertThrows(Fault.class,()->CouponReservedEvent.parse(withAmount));
    var mismatched=event().put("eventId",UUID.randomUUID().toString());assertThrows(Fault.class,()->CouponReservedEvent.parse(mismatched));
    var numericUser=event().put("userId",7);assertThrows(Fault.class,()->CouponReservedEvent.parse(numericUser));
  }
}
