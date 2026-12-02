/* 错误映射测试：永久失败（结构漂移、未知路由）不得报告为可重试，依赖故障仍可重试。 */
package com.seckillmall.order.business;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.sql.SQLException;
import org.junit.jupiter.api.Test;
import org.springframework.dao.QueryTimeoutException;
import org.springframework.http.HttpMethod;
import org.springframework.jdbc.BadSqlGrammarException;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.servlet.resource.NoResourceFoundException;

class ErrorsTest {
  /** 以最小控制器直接抛出目标异常，验证Errors的HTTP映射，不启动真实依赖。 */
  @RestController static class Probe {
    @GetMapping("/probe/unknown-route") void unknownRoute() throws Exception {
      throw new NoResourceFoundException(HttpMethod.GET, "/probe/missing");
    }
    @GetMapping("/probe/schema") void schema() {
      throw new BadSqlGrammarException("shop_orders","SELECT goods_amount_fen FROM shop_orders",
          new SQLException("Unknown column 'goods_amount_fen' in 'field list'"));
    }
    @GetMapping("/probe/dependency") void dependency() {
      throw new QueryTimeoutException("redis timeout");
    }
    @GetMapping("/probe/fault") void fault() { throw new Fault(409, "SOLD_OUT"); }
  }
  private final MockMvc mvc =
      MockMvcBuilders.standaloneSetup(new Probe()).setControllerAdvice(new Errors()).build();

  @Test void unknownRouteIsNotFoundAndNotRetryable() throws Exception {
    mvc.perform(get("/probe/unknown-route"))
        .andExpect(status().isNotFound())
        .andExpect(jsonPath("$.code").value("NOT_FOUND"))
        .andExpect(jsonPath("$.retryable").value(false));
  }

  @Test void schemaDriftIsPermanentFailure() throws Exception {
    mvc.perform(get("/probe/schema"))
        .andExpect(status().isInternalServerError())
        .andExpect(jsonPath("$.code").value("SCHEMA_MISMATCH"))
        .andExpect(jsonPath("$.retryable").value(false));
  }

  @Test void dependencyFailureStaysRetryable() throws Exception {
    mvc.perform(get("/probe/dependency"))
        .andExpect(status().isServiceUnavailable())
        .andExpect(jsonPath("$.code").value("DEPENDENCY_UNAVAILABLE"))
        .andExpect(jsonPath("$.retryable").value(true));
  }

  @Test void businessFaultKeepsItsStatusAndIsNotRetryable() throws Exception {
    mvc.perform(get("/probe/fault"))
        .andExpect(status().isConflict())
        .andExpect(jsonPath("$.code").value("SOLD_OUT"))
        .andExpect(jsonPath("$.retryable").value(false));
  }
}
