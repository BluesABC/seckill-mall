package com.seckillmall.order.business;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.http.HttpServletRequest;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.ArrayList;
import java.util.Map;
import java.util.concurrent.Semaphore;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.web.bind.annotation.*;

/** 商城客服只发送当前对话与公开商城规则，不访问订单或账号资料。 */
@RestController
@ConditionalOnProperty(name="mall.business-enabled", havingValue="true")
public class SupportChat {
  private final Sessions sessions;
  private final Cache cache;
  private final Catalog catalog;
  private final ObjectMapper json;
  private final Semaphore slots = new Semaphore(4);
  private final HttpClient client = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(5)).build();

  public SupportChat(Sessions sessions, Cache cache, Catalog catalog, ObjectMapper json) {
    this.sessions = sessions;
    this.cache = cache;
    this.catalog = catalog;
    this.json = json;
  }

  @PostMapping({"/api/support/chat", "/api/support/knowledge"})
  public Object chat(@RequestBody JsonNode body, HttpServletRequest request) {
    long user = sessions.auth(request.getHeader("Authorization")).userId();
    Input.fields(body, "messages");
    var history = body.get("messages");
    if (history == null || !history.isArray() || history.size() < 1 || history.size() > 9)
      throw new Fault(400, "INVALID_ARGUMENT");
    var messages = new ArrayList<Map<String,String>>();
    for (int i = 0; i < history.size(); i++) {
      var entry = history.get(i);
      Input.fields(entry, "role", "content");
      String expected = i % 2 == 0 ? "user" : "assistant";
      if (!expected.equals(Input.text(entry, "role", 1, 12)))
        throw new Fault(400, "INVALID_ARGUMENT");
      messages.add(Map.of("role", expected, "content", Input.text(entry, "content", 1, 1000)));
    }
    if (history.size() % 2 == 0) throw new Fault(400, "INVALID_ARGUMENT");
    var question = SupportKnowledge.conversation(messages.stream()
        .filter(entry -> "user".equals(entry.get("role")))
        .map(entry -> entry.get("content")).toList());
    var rule = SupportKnowledge.retrieve(messages.getLast().get("content"));
    if (rule != null && !question.cart())
      return Map.of("answer", rule.answer(), "source", rule.title());
    String latest = messages.getLast().get("content");
    if (question.search() && latest.matches(".*(?:便宜一点|便宜点|预算再低一点)[？?。 ]*"))
      return Map.of("answer", "想把预算降到多少元？告诉我上限，我会保留其他筛选条件。");
    if (question.search()) {
      var items = catalog.supportProducts(question.name(), question.category(), question.color(),
          question.size(), question.budget());
      return Map.of("answer", items.isEmpty() ? "没有找到符合条件的有货商品。"
          : question.cart() ? "请选择尺码和数量，再确认加购。" : "找到以下符合条件的有货商品。",
          "items", items);
    }
    // Python编排只复用公开检索，不在同一轮再次调用Java模型兜底。
    if (request.getRequestURI().endsWith("/knowledge"))
      return Map.of("answer", "请告诉我商品名称、尺码或具体规则问题；也可以查询订单或申请售后。");
    String endpoint = System.getenv("MALL_SUPPORT_ENDPOINT");
    String key = System.getenv("MALL_SUPPORT_API_KEY");
    String model = System.getenv("MALL_SUPPORT_MODEL");
    if (endpoint == null || endpoint.isBlank() || key == null || key.isBlank() || model == null || model.isBlank())
      throw new Fault(503, "SUPPORT_NOT_CONFIGURED");
    var count = cache.eval("local n=redis.call('INCR',KEYS[1]); if n==1 then redis.call('EXPIRE',KEYS[1],60) end; return {tostring(n)}",
        cache.prefix + ":support-limit:" + user);
    if (Integer.parseInt(count.get(0)) > 8 || !slots.tryAcquire())
      throw new Fault(429, "RATE_LIMITED");
    try {
      var uri = URI.create(endpoint);
      if (!"https".equals(uri.getScheme()) || uri.getHost() == null || uri.getUserInfo() != null)
        throw new Fault(503, "SUPPORT_NOT_CONFIGURED");
      messages.addFirst(Map.of("role", "system", "content", """
          你是商城客服。帮助用户明确商品名称、尺码、预算或要查询的规则。
          当前没有查到可引用的规则或商品。不要编造商品、价格、库存、政策或订单事实。
          不索取密码、验证码、支付凭据或地址。不执行写操作。
          只输出简短中文，最多150字符，最多问一个问题。
          """));
      var outbound = HttpRequest.newBuilder(uri).timeout(Duration.ofSeconds(20))
          .header("Authorization", "Bearer " + key)
          .header("Content-Type", "application/json")
          .POST(HttpRequest.BodyPublishers.ofString(json.writeValueAsString(
              Map.of("model", model, "messages", messages, "max_tokens", 1200)))).build();
      var response = client.send(outbound, HttpResponse.BodyHandlers.ofString());
      if (response.statusCode() != 200) throw new Fault(503, "SUPPORT_UNAVAILABLE");
      String answer = json.readTree(response.body()).path("choices").path(0).path("message").path("content").asText("");
      if (answer.isBlank()) throw new Fault(503, "SUPPORT_UNAVAILABLE");
      // 超限回复使用安全兜底，避免截断金额、条件或链接。
      if (answer.codePointCount(0, answer.length()) > 150
          || answer.chars().filter(ch -> ch == '？' || ch == '?').count() > 1)
        answer = "这次没能整理出简短答复。可以告诉我你最想确认哪一项吗？";
      return Map.of("answer", answer);
    } catch (Fault e) {
      throw e;
    } catch (InterruptedException e) {
      Thread.currentThread().interrupt();
      throw new Fault(503, "SUPPORT_UNAVAILABLE");
    } catch (Exception e) {
      throw new Fault(503, "SUPPORT_UNAVAILABLE");
    } finally {
      slots.release();
    }
  }
}
