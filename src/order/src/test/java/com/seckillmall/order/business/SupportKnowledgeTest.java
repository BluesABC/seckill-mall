package com.seckillmall.order.business;

import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class SupportKnowledgeTest {
  @Test void combinedFiltersDoNotBecomeProductName() {
    var query = SupportKnowledge.parse("有没有42码、500元以内的黑色跑鞋？");
    assertEquals("", query.name());
    assertEquals("42", query.size());
    assertEquals(50000, query.budget());
    assertEquals("黑", query.color());
    assertEquals("跑步", query.category());
    assertFalse(query.cart());
  }

  @Test void cartKeepsModelNameAndHalfSize() {
    var query = SupportKnowledge.parse("把 Air Max 42.5 码加入购物车");
    assertTrue(query.cart());
    assertEquals("Air Max", query.name());
    assertEquals("42.5", query.size());
  }

  @Test void timeoutParaphraseHasSource() {
    assertEquals("支付与超时规则", SupportKnowledge.retrieve("秒杀订单多久不付会取消").title());
    assertNull(SupportKnowledge.retrieve("天气如何"));
  }
  @Test void followUpKeepsOtherFiltersAndNeverCarriesCartIntent() {
    var query = SupportKnowledge.conversation(java.util.List.of(
        "把42码、500元以内的黑色跑鞋加入购物车", "换成43码", "预算再低一点", "预算350元"));
    assertEquals("43", query.size());
    assertEquals("黑", query.color());
    assertEquals("跑步", query.category());
    assertEquals(35000, query.budget());
    assertFalse(query.cart());
  }

  @Test void policyQuestionClearsCatalogContext() {
    var query = SupportKnowledge.conversation(java.util.List.of(
        "有没有42码黑色跑鞋", "怎么支付", "换成43码"));
    assertEquals("43", query.size());
    assertEquals("", query.color());
    assertEquals("", query.category());
  }
}
