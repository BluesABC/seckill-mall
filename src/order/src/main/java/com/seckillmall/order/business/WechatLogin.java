
package com.seckillmall.order.business;

import com.fasterxml.jackson.databind.JsonNode;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.time.Duration;
import java.util.HexFormat;
import java.util.Map;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.http.ResponseCookie;
import org.springframework.web.bind.annotation.*;

/** 微信网站 OAuth，授权身份只能登录已绑定的普通商城账号。 */
@RestController
@ConditionalOnProperty(name = "mall.business-enabled", havingValue = "true")
public final class WechatLogin {
  private final Store store;
  private final Sessions sessions;
  private final Cache cache;
  private final String appId;
  private final String secret;
  private final String origin;
  private final boolean fixture;
  private final SecureRandom random = new SecureRandom();
  private final HttpClient client = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(3)).build();

  WechatLogin(Store store, Sessions sessions, Cache cache,
      @Value("${mall.wechat-login-app-id:}") String appId,
      @Value("${mall.wechat-login-app-secret:}") String secret,
      @Value("${mall.wechat-login-origin:}") String origin,
      @Value("${mall.wechat-login-fixture:false}") boolean fixture) {
    this.store = store;
    this.sessions = sessions;
    this.cache = cache;
    this.appId = appId;
    this.secret = secret;
    this.origin = origin;
    this.fixture = fixture;
    if (!origin.isBlank()) {
      URI uri = URI.create(origin);
      if (!"https".equals(uri.getScheme()) || uri.getHost() == null || uri.getUserInfo() != null
          || !uri.getPath().isEmpty() || uri.getQuery() != null || uri.getFragment() != null
          || (fixture && !"127.0.0.1".equals(uri.getHost())))
        throw new IllegalArgumentException("Invalid WeChat login origin");
    }
  }

  private boolean enabled(HttpServletRequest r) {
    return r.isSecure() && !appId.isBlank() && !secret.isBlank() && !origin.isBlank();
  }

  @GetMapping("/api/auth/wechat/config")
  Map<String, Boolean> config(HttpServletRequest r) {
    return Map.of("enabled", enabled(r), "fixture", enabled(r) && fixture);
  }

  @PostMapping("/api/auth/wechat/start")
  Map<String, String> start(HttpServletRequest r, HttpServletResponse response) {
    return startFlow(r, response, "");
  }

  @PostMapping("/api/auth/wechat/bind")
  Map<String, String> bind(@RequestBody JsonNode body, HttpServletRequest r, HttpServletResponse response) {
    String authorization = r.getHeader("Authorization");
    Input.fields(body, "password");
    var identity = sessions.auth(authorization);
    if (!identity.role().equals("USER")) throw new Fault(403, "FORBIDDEN");
    sessions.limit("wechat-bind:" + identity.userId(), 10);
    var user = store.one("SELECT password_hash FROM users WHERE id=?", identity.userId());
    sessions.verifyPassword(user, Sessions.loginPassword(body));
    return startFlow(r, response, Cache.hash(authorization.substring(7)));
  }

  private Map<String, String> startFlow(HttpServletRequest r, HttpServletResponse response, String sessionDigest) {
    if (!enabled(r)) throw new Fault(503, "WECHAT_LOGIN_UNAVAILABLE");
    sessions.limit("wechat-start:" + Cache.hash(r.getRemoteAddr()), 20);
    String state = randomHex(32), nonce = randomHex(32);
    cache.redis.opsForValue().set(stateKey(state), Cache.hash(nonce) + sessionDigest, Duration.ofMinutes(5));
    nonceCookie(response, nonce, 300);
    String provider = fixture ? "http://127.0.0.1:18086/authorize" : "https://open.weixin.qq.com/connect/qrconnect";
    String url = provider + "?appid=" + url(appId) + "&redirect_uri="
        + url(origin + "/api/auth/wechat/callback")
        + "&response_type=code&scope=snsapi_login&state=" + state + "#wechat_redirect";
    return Map.of("url", url);
  }

  @GetMapping("/api/auth/wechat/callback")
  void callback(@RequestParam(defaultValue = "") String code, @RequestParam(defaultValue = "") String state,
      HttpServletRequest r, HttpServletResponse response) throws IOException {
    if (!enabled(r)) throw new Fault(503, "WECHAT_LOGIN_UNAVAILABLE");
    String nonce = r.getHeader("X-Mall-Wechat-Nonce");
    if (!state.matches("[0-9a-f]{64}") || nonce == null || !nonce.matches("[0-9a-f]{64}")) {
      redirect(response, "invalid");
      return;
    }
    var consumed = cache.eval("local v=redis.call('GET',KEYS[1]);"
        + "if not v or string.sub(v,1,64)~=ARGV[1] then return {'INVALID'} end;"
        + "redis.call('DEL',KEYS[1]);return {string.sub(v,65)}", stateKey(state), Cache.hash(nonce));
    String binding = consumed.getFirst();
    if (binding.equals("INVALID")) {
      redirect(response, "invalid");
      return;
    }
    nonceCookie(response, "", 0);
    if (code.isBlank()) {
      redirect(response, "cancelled");
      return;
    }
    try {
      String openId = exchange(code);
      if (!binding.isEmpty()) {
        bindIdentity(binding, openId);
        redirect(response, "bound");
        return;
      }
      var login = loginIdentity(openId);
      if (login == null) {
        redirect(response, "unbound");
        return;
      }
      String marker = randomHex(16);
      Api.sessionCookie(response, marker + "." + login.get("token"), 7200);
      redirect(response, "session/" + marker + "/" + login.get("expiresAtMs"));
    } catch (Fault failure) {
      redirect(response, failure.status == 409 ? "conflict" : "invalid");
    } catch (org.springframework.dao.DuplicateKeyException conflict) {
      redirect(response, "conflict");
    }
  }

  private void bindIdentity(String digest, String openId) {
    var identity = sessions.authDigest(digest);
    if (!identity.role().equals("USER")) throw new Fault(403, "FORBIDDEN");
    store.transaction(() -> {
      long id = identity.userId();
      store.one("SELECT id FROM users WHERE id=? FOR UPDATE", id);
      if (!sessions.authDigest(digest).role().equals("USER")) throw new Fault(403, "FORBIDDEN");
      var prior = store.one("SELECT app_id,open_id FROM wechat_login_accounts WHERE user_id=?", id);
      if (prior != null) {
        if (!appId.equals(prior.get("app_id")) || !openId.equals(prior.get("open_id"))) throw new Fault(409, "WECHAT_BIND_CONFLICT");
      } else {
        store.db.update("INSERT INTO wechat_login_accounts(user_id,app_id,open_id) VALUES(?,?,?)",
            id, appId, openId);
      }
      return null;
    });
  }

  private Map<String, Object> loginIdentity(String openId) {
    var linked = store.one("SELECT user_id FROM wechat_login_accounts WHERE app_id=? AND open_id=?", appId, openId);
    if (linked == null) return null;
    long id = Store.number(linked, "user_id");
    return store.transaction(() -> {
      var user = store.one("SELECT role,enabled FROM users WHERE id=? FOR UPDATE", id);
      if (user == null || !Store.flag(user, "enabled") || !user.get("role").equals("USER"))
        throw new Fault(401, "UNAUTHENTICATED");
      return sessions.issueSession(id, "USER", store.now() + 7200000);
    });
  }

  private String exchange(String code) {
    if (!code.matches("[A-Za-z0-9_-]{1,128}")) throw new Fault(401, "WECHAT_LOGIN_FAILED");
    String endpoint = fixture ? "http://mock-wechat:8080/token" : "https://api.weixin.qq.com/sns/oauth2/access_token";
    URI uri = URI.create(endpoint + "?appid=" + url(appId) + "&secret=" + url(secret)
        + "&code=" + url(code) + "&grant_type=authorization_code");
    try {
      var reply = client.send(HttpRequest.newBuilder(uri).timeout(Duration.ofSeconds(5)).GET().build(),
          HttpResponse.BodyHandlers.ofString());
      if (reply.statusCode() != 200 || reply.body().length() > 8192) throw new Fault(401, "WECHAT_LOGIN_FAILED");
      var data = cache.json(reply.body());
      String openId = data.path("openid").asText();
      if (data.path("errcode").asInt(0) != 0 || data.path("access_token").asText().isBlank()
          || !openId.matches("[A-Za-z0-9_-]{1,128}"))
        throw new Fault(401, "WECHAT_LOGIN_FAILED");
      return openId;
    } catch (InterruptedException interrupted) {
      Thread.currentThread().interrupt();
      throw new Fault(503, "WECHAT_LOGIN_UNAVAILABLE");
    } catch (IOException failure) {
      throw new Fault(503, "WECHAT_LOGIN_UNAVAILABLE");
    }
  }

  private void redirect(HttpServletResponse response, String result) throws IOException {
    response.sendRedirect(origin + "/#/wechat/result/" + result);
  }

  private static void nonceCookie(HttpServletResponse response, String value, int maxAge) {
    response.addHeader("Set-Cookie", ResponseCookie.from("__Host-mall-wx", value)
        .secure(true).httpOnly(true).sameSite("Lax").path("/").maxAge(maxAge).build().toString());
  }

  private String stateKey(String state) {
    return cache.prefix + ":wx-login:" + Cache.hash(state);
  }

  private String randomHex(int length) {
    return HexFormat.of().formatHex(random.generateSeed(length));
  }

  private static String url(String value) {
    return URLEncoder.encode(value, StandardCharsets.UTF_8);
  }
}

