package com.seckillmall.order.business;

import com.fasterxml.jackson.databind.JsonNode;

/** C++/Redis→RocketMQ→Java抢券消息契约；不接收消息声明的面额或管理员权限。 */
public record CouponReservedEvent(String eventId,String requestId,String reservationId,long userId,
                                  long campaignId,long ruleVersion,String epoch,long createdAtMs) {
  public static CouponReservedEvent parse(JsonNode value){
    Input.fields(value,"schemaVersion","eventType","eventId","requestId","reservationId","userId","campaignId","ruleVersion","epoch","createdAtMs");
    if(!value.get("schemaVersion").isInt()||value.get("schemaVersion").intValue()!=1||!"COUPON_RESERVED".equals(Input.text(value,"eventType",1,40)))throw new Fault(400,"INVALID_COUPON_EVENT");
    String event=Input.uuid(Input.text(value,"eventId",36,36)),reservation=Input.uuid(Input.text(value,"reservationId",36,36));
    if(!event.equals(reservation))throw new Fault(400,"INVALID_COUPON_EVENT");
    return new CouponReservedEvent(event,Input.uuid(Input.text(value,"requestId",36,36)),reservation,Input.id(value,"userId"),Input.id(value,"campaignId"),Input.id(value,"ruleVersion"),Input.uuid(Input.text(value,"epoch",36,36)),Input.id(value,"createdAtMs"));
  }
}
