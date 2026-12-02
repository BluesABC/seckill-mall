package com.seckillmall.order.business;
import java.util.*;
import org.springframework.dao.DataAccessException;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.jdbc.BadSqlGrammarException;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.servlet.NoHandlerFoundException;
import org.springframework.web.servlet.resource.NoResourceFoundException;
/**
 * 将业务异常、参数错误和依赖故障映射为统一HTTP错误体。
 *
 * <p>可重试性由错误本身决定，不按5xx一刀切：结构漂移和未知路由属于永久失败，
 * 客户端重试只会得到同样结果，必须标记不可重试并给出可诊断的分类，否则页面会
 * 一直显示无用的“重新查询”。
 *
 * <p>业务链路与阅读顺序见 docs/CODE-READING.md。
 */
@RestControllerAdvice
public class Errors {
  @ExceptionHandler(Fault.class)
  public ResponseEntity<?> fault(Fault f) {
    return reply(f.status, f.code, f.status >= 500 || f.status == 429);
  }
  @ExceptionHandler(DuplicateKeyException.class)
  public ResponseEntity<?> duplicate() {
    return reply(409, "CONFLICT", false);
  }
  /**
   * 未知路由与缺失静态资源应为404；映射成500会让部署漂移（旧前端调用新接口）
   * 看起来像服务端崩溃，并诱导客户端重试。
   */
  @ExceptionHandler({NoResourceFoundException.class, NoHandlerFoundException.class})
  public ResponseEntity<?> unknownRoute() {
    return reply(404, "NOT_FOUND", false);
  }
  /**
   * SQL语法/未知列/未知表说明数据库结构落后于代码，属于永久失败：必须先执行
   * scripts/data.py migrate。ERR日志只记录驱动原因用于定位，不回传SQL或库结构。
   */
  @ExceptionHandler(BadSqlGrammarException.class)
  public ResponseEntity<?> schemaMismatch(BadSqlGrammarException e) {
    Throwable cause = e.getCause() == null ? e : e.getCause();
    System.err.println("schema-mismatch cause=" + cause.getMessage());
    return reply(500, "SCHEMA_MISMATCH", false);
  }
  @ExceptionHandler({DataAccessException.class,
      org.springframework.data.redis.RedisConnectionFailureException.class})
  public ResponseEntity<?>
  dependency(Exception e) {
    System.err.println("dependency error=" + e.getClass().getSimpleName()
        + " cause=" + (e.getCause() == null ? "none" : e.getCause().toString()));
    return reply(503, "DEPENDENCY_UNAVAILABLE", true);
  }
  @ExceptionHandler({HttpMessageNotReadableException.class,
      org.springframework.web.method.annotation.MethodArgumentTypeMismatchException.class})
  public ResponseEntity<?>
  invalid() {
    return reply(400, "INVALID_ARGUMENT", false);
  }
  @ExceptionHandler(Exception.class)
  public ResponseEntity<?> unexpected(Exception e) {
    System.err.println("order-api error=" + e.getClass().getSimpleName());
    return reply(500, "INTERNAL_ERROR", true);
  }
  private static ResponseEntity<?> reply(int status, String code, boolean retryable) {
    return ResponseEntity.status(status).body(Map.of("code", code, "message", code, "traceId",
        UUID.randomUUID().toString(), "retryable", retryable));
  }
}
