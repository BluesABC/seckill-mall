package com.seckillmall.order.business;

import com.fasterxml.jackson.databind.JsonNode;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.http.ResponseCookie;
import java.util.*;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.web.bind.annotation.*;

/**
 * Java业务HTTP入口：负责参数边界、身份/管理员鉴权和委派，不承担Redis预扣。
 *
 * <p>业务链路与阅读顺序见 docs/CODE-READING.md。
 */
@RestController
@ConditionalOnProperty(name = "mall.business-enabled", havingValue = "true")
public class Api {
  private final Store store;
  private final Sessions sessions;
  private final Catalog catalog;
  private final Orders orders;
  private final Workers workers;
  public Api(Store s, Sessions a, Catalog c, Orders o, Workers w) {
    store = s;
    sessions = a;
    catalog = c;
    orders = o;
    workers = w;
  }
  private Sessions.Identity identity(HttpServletRequest r) {
    return sessions.auth(r.getHeader("Authorization"));
  }
  private void admin(HttpServletRequest r) {
    identity(r).admin();
  }
  /**
   * 认证接口：注册、登录和会话生命周期；IP取可信代理处理后的请求来源。
   */
  @PostMapping("/api/auth/register")
  @ResponseStatus(org.springframework.http.HttpStatus.CREATED)
  public Object register(@RequestBody JsonNode b, HttpServletRequest r) {
    return sessions.register(b, r.getRemoteAddr());
  }
  @PostMapping("/api/auth/login")
  public Object login(@RequestBody JsonNode b, HttpServletRequest r, HttpServletResponse response) {
    if ("1".equals(r.getHeader("X-Mall-Browser")) && !r.isSecure())
      throw new Fault(400, "HTTPS_REQUIRED");
    var session = sessions.login(b, r.getRemoteAddr());
    if (!browserSession(r))
      return session;
    var data = new HashMap<>(session);
    String id = UUID.randomUUID().toString().replace("-", "");
    String token = data.remove("token").toString();
    data.put("browserSessionId", id);
    sessionCookie(response, id + "." + token, 7200);
    return data;
  }
  @PostMapping("/api/auth/logout")
  public Object logout(HttpServletRequest r, HttpServletResponse response) {
    identity(r);
    sessions.logout(r.getHeader("Authorization"));
    clearBrowserSession(r, response);
    return Map.of("status", "LOGGED_OUT");
  }
  @PostMapping("/api/auth/logout-all")
  public Object logoutAll(HttpServletRequest r, HttpServletResponse response) {
    sessions.logoutAll(r.getHeader("Authorization"));
    clearBrowserSession(r, response);
    return Map.of("status", "LOGGED_OUT");
  }
  @PostMapping("/api/auth/password")
  public Object changePassword(@RequestBody JsonNode body, HttpServletRequest r, HttpServletResponse response) {
    sessions.changePassword(r.getHeader("Authorization"), body);
    clearBrowserSession(r, response);
    return Map.of("status", "PASSWORD_CHANGED");
  }
  @GetMapping("/api/auth/mfa")
  public Object mfaStatus(HttpServletRequest r) {
    if (!r.isSecure()) throw new Fault(400, "HTTPS_REQUIRED");
    return sessions.mfaStatus(r.getHeader("Authorization"));
  }
  @PostMapping("/api/auth/mfa/enroll")
  public Object beginMfa(@RequestBody JsonNode body, HttpServletRequest r) {
    if (!r.isSecure()) throw new Fault(400, "HTTPS_REQUIRED");
    return sessions.enrollMfa(r.getHeader("Authorization"), body, false);
  }
  @PostMapping("/api/auth/mfa/confirm")
  public Object confirmMfa(@RequestBody JsonNode body, HttpServletRequest r, HttpServletResponse response) {
    if (!r.isSecure()) throw new Fault(400, "HTTPS_REQUIRED");
    var result = sessions.enrollMfa(r.getHeader("Authorization"), body, true);
    clearBrowserSession(r, response);
    return result;
  }
  private static boolean browserSession(HttpServletRequest r) {
    return r.isSecure() && "1".equals(r.getHeader("X-Mall-Browser"));
  }
  private static void clearBrowserSession(HttpServletRequest r, HttpServletResponse response) {
    if (browserSession(r))
      sessionCookie(response, "", 0);
  }
  static void sessionCookie(HttpServletResponse response, String value, int maxAge) {
    response.addHeader("Set-Cookie", ResponseCookie.from("__Host-mall", value)
        .secure(true).httpOnly(true).sameSite("Strict").path("/").maxAge(maxAge).build().toString());
  }
  /** 只返回当前登录账号的公开资料字段。 */
  @GetMapping("/api/auth/profile")
  public Object profile(HttpServletRequest r) {
    return Store.wire(store.one("SELECT id AS userId,username,role,created_at_ms AS createdAtMs FROM users WHERE id=?",identity(r).userId()));
  }
  @GetMapping("/api/auth/me")
  public Object me(HttpServletRequest r) {
    var i = identity(r);
    return Map.of("userId", Long.toString(i.userId()), "role", i.role());
  }
  /**
   * 公共查询接口：目录卡片、全部真实尺码及活动；请求参数仍执行严格白名单检查。
   */
  @GetMapping("/api/goods")
  public Object goods() {
    return Map.of("items", catalog.products());
  }
  @GetMapping("/api/goods/catalog")
  public Object goodsPage(@RequestParam Map<String, String> p) {
    if (!Set.of("q", "category", "maxPriceFen", "sort", "page", "size")
            .containsAll(p.keySet())) {
      throw new Fault(400, "INVALID_ARGUMENT");
    }
    return catalog.productPage(p.getOrDefault("q", ""), p.getOrDefault("category", ""),
        p.get("maxPriceFen"), p.getOrDefault("sort", "featured"), p.get("page"), p.get("size"));
  }
  @GetMapping("/api/goods/{id}")
  public Object good(@PathVariable String id) {
    return catalog.product(Input.id(id));
  }
  @GetMapping("/api/activities")
  public Object activities() {
    return Map.of("items", catalog.activities());
  }
  /**
   * 用户订单接口：身份从Bearer会话取得，查询始终限定当前用户。
   */
  @GetMapping("/api/orders")
  public Object orders(HttpServletRequest r) {
    return Map.of("items", orders.list(identity(r).userId()));
  }
  @GetMapping("/api/order/status")
  public Object status(@RequestParam Map<String, String> p, HttpServletRequest r) {
    if (!Set.of("orderId", "activityId", "skuId", "requestId").containsAll(p.keySet()))
      throw new Fault(400, "INVALID_ARGUMENT");
    return orders.query(identity(r).userId(), p.get("orderId"),
        p.containsKey("activityId") ? Input.id(p.get("activityId")) : null,
        p.containsKey("skuId") ? Input.id(p.get("skuId")) : null, p.get("requestId"));
  }
  @GetMapping("/api/order/payment")
  public Object payment(@RequestParam Map<String,String> p,HttpServletRequest r) {
    if (!p.keySet().equals(Set.of("orderId"))) throw new Fault(400,"INVALID_ARGUMENT");
    return orders.paymentDetails(identity(r).userId(),p.get("orderId"));
  }
  @PostMapping("/api/order/refund")
  public Object refund(@RequestBody JsonNode b,HttpServletRequest r) {
    return orders.refund(identity(r).userId(),b);
  }
  @PostMapping("/api/order/pay")
  public Object pay(@RequestBody JsonNode b, HttpServletRequest r) {
    return orders.pay(identity(r).userId(), b);
  }
  /**
   * 管理员接口起点：每个入口都在服务端复核ADMIN，不依赖前端菜单显隐。
   */
  @GetMapping("/api/admin/users")
  public Object users(HttpServletRequest r) {
    admin(r);
    return Map.of("items",
        store.db
            .queryForList("SELECT id AS userId,username,role,enabled,created_at_ms AS createdAtMs "
                          + "FROM users ORDER BY id LIMIT 100")
            .stream()
            .map(Store::wire)
            .toList());
  }
  @PatchMapping("/api/admin/users/{id}")
  public Object user(@PathVariable String id, @RequestBody JsonNode b, HttpServletRequest r) {
    Input.fields(b, "enabled");
    if (!b.get("enabled").isBoolean())
      throw new Fault(400, "INVALID_ARGUMENT");
    sessions.enable(identity(r), Input.id(id), b.get("enabled").booleanValue());
    return Map.of("status", "UPDATED");
  }
  @PostMapping("/api/admin/goods")
  @ResponseStatus(org.springframework.http.HttpStatus.CREATED)
  public Object createGoods(@RequestBody JsonNode b, HttpServletRequest r) {
    admin(r);
    return catalog.createProduct(b);
  }
  @PostMapping("/api/admin/goods/{id}/skus")
  @ResponseStatus(org.springframework.http.HttpStatus.CREATED)
  public Object createSku(@PathVariable String id, @RequestBody JsonNode b,
      HttpServletRequest r) {
    admin(r);
    return catalog.createSku(Input.id(id), b);
  }
  @GetMapping("/api/admin/goods")
  public Object adminGoods(HttpServletRequest r) {
    admin(r);
    return Map.of("items", store.db.queryForList(
        "SELECT g.id AS goodsId,g.title,g.description,g.image_url AS imageUrl,g.enabled,"
        + "s.id AS skuId,s.size_eu AS sizeEu,s.category,s.colorway,s.price_fen AS priceFen,s.unallocated_stock AS unallocatedStock "
        + "FROM goods g JOIN skus s ON s.goods_id=g.id ORDER BY g.id DESC,s.id ASC LIMIT 100")
        .stream().map(Store::wire).toList());
  }
  @PatchMapping("/api/admin/skus/{id}")
  public Object skuAttributes(@PathVariable String id,@RequestBody JsonNode b,HttpServletRequest r){
    admin(r);Input.fields(b,"sizeEu","category","colorway");
    String size=Input.text(b,"sizeEu",0,8),category=Input.text(b,"category",0,16),color=Input.text(b,"colorway",0,64);
    if(!size.isEmpty()&&!size.matches("(?:3[5-9]|4[0-9]|50)(?:\\.5)?"))throw new Fault(400,"INVALID_ARGUMENT");
    if(!Set.of("","跑步","篮球","休闲","训练").contains(category))throw new Fault(400,"INVALID_ARGUMENT");
    long sku=Input.id(id);
    store.transaction(()->{
      var existing=store.one("SELECT goods_id FROM skus WHERE id=? FOR UPDATE",sku);
      if(existing==null)throw new Fault(404,"NOT_FOUND");
      long goodsId=Store.number(existing,"goods_id");
      store.one("SELECT id FROM goods WHERE id=? FOR UPDATE",goodsId);
      if(store.db.queryForObject("SELECT COUNT(*) FROM activity_stock WHERE sku_id=?",Long.class,sku)>0)throw new Fault(409,"SKU_IN_USE");
      if(!size.isEmpty()&&store.db.queryForObject("SELECT COUNT(*) FROM skus WHERE goods_id=? AND size_eu=? AND id<>?",Long.class,goodsId,size,sku)>0)throw new Fault(409,"SKU_SIZE_EXISTS");
      store.db.update("UPDATE skus SET size_eu=?,category=?,colorway=? WHERE id=?",size,category,color,sku);return null;
    });
    return Map.of("status","UPDATED");
  }
  @PatchMapping("/api/admin/goods/{id}")
  public Object updateGoods(
      @PathVariable String id, @RequestBody JsonNode b, HttpServletRequest r) {
    admin(r);
    catalog.updateProduct(Input.id(id), b);
    return Map.of("status", "UPDATED");
  }
  @PostMapping("/api/admin/activities")
  @ResponseStatus(org.springframework.http.HttpStatus.CREATED)
  public Object activity(@RequestBody JsonNode b, HttpServletRequest r) {
    admin(r);
    return catalog.createActivity(b);
  }
  @PostMapping("/api/admin/activities/{id}/activate")
  public Object activate(@PathVariable String id, @RequestBody JsonNode b, HttpServletRequest r) {
    admin(r);
    Input.fields(b, "skuId");
    catalog.activate(Input.id(id), Input.id(b, "skuId"));
    return Map.of("status", "ACTIVE");
  }
  @PostMapping("/api/admin/activities/{id}/end")
  public Object end(@PathVariable String id, @RequestBody JsonNode b, HttpServletRequest r) {
    admin(r);
    Input.fields(b, "skuId");
    catalog.end(Input.id(id), Input.id(b, "skuId"));
    return Map.of("status", "ENDED");
  }
  @GetMapping("/api/admin/orders")
  public Object adminOrders(HttpServletRequest r) {
    admin(r);
    return Map.of("items",
        store.db
            .queryForList("SELECT id AS orderId,user_id AS userId,status AS orderState,amount_fen "
                          + "AS amountFen,created_at_ms AS createdAtMs FROM orders ORDER BY "
                          + "created_at_ms DESC LIMIT 100")
            .stream()
            .map(Store::wire)
            .toList());
  }
  /**
   * 恢复诊断与受控重放：展示持久失败事实，原消息身份不得因手动重放而改变。
   */
  @GetMapping("/api/admin/recovery")
  public Object recovery(HttpServletRequest r) {
    admin(r);
    return Map.of("items",
        store.db
            .queryForList("SELECT message_hash AS messageHash,status,attempts,reason,updated_at_ms "
                          + "AS updatedAtMs FROM mq_failures ORDER BY updated_at_ms DESC LIMIT 100")
            .stream()
            .map(Store::wire)
            .toList(),
        "metrics", workers.metrics());
  }
  @PostMapping("/api/admin/recovery/{hash}/replay")
  public Object replay(@PathVariable String hash, HttpServletRequest r) {
    admin(r);
    return workers.replay(hash);
  }
  @PostMapping("/api/admin/recovery/run")
  public Object run(HttpServletRequest r) {
    admin(r);
    workers.tick();
    return workers.metrics();
  }
}
