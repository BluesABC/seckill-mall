package com.seckillmall.order.business;

import com.fasterxml.jackson.databind.JsonNode;
import jakarta.annotation.PreDestroy;
import jakarta.servlet.http.HttpServletRequest;
import java.net.URI;
import java.security.SecureRandom;
import java.util.HexFormat;
import java.util.Map;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.mail.SimpleMailMessage;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.web.bind.annotation.*;

/** 邮箱归属验证和找回密码。数据库只存一次性链接的摘要。 */
@RestController
@ConditionalOnProperty(name = "mall.business-enabled", havingValue = "true")
public final class EmailRecovery {
  private static final String RESET = "RESET";
  private static final String VERIFY = "VERIFY";
  private final Store store;
  private final Sessions sessions;
  private final JavaMailSender mail;
  private final String from;
  private final String origin;
  private final SecureRandom random = new SecureRandom();
  private final ThreadPoolExecutor delivery = new ThreadPoolExecutor(
      1, 1, 0, TimeUnit.SECONDS, new ArrayBlockingQueue<>(32), new ThreadPoolExecutor.AbortPolicy());

  EmailRecovery(Store store, Sessions sessions, ObjectProvider<JavaMailSender> mail,
      @Value("${mall.account-mail-from:}") String from,
      @Value("${mall.account-origin:}") String origin) {
    this.store = store;
    this.sessions = sessions;
    this.mail = mail.getIfAvailable();
    this.from = from;
    this.origin = origin;
    if (!origin.isBlank()) {
      URI uri = URI.create(origin);
      if (!"https".equals(uri.getScheme()) || uri.getHost() == null || uri.getUserInfo() != null
          || !uri.getPath().isEmpty() || uri.getQuery() != null || uri.getFragment() != null)
        throw new IllegalArgumentException("Account origin must be a bare HTTPS origin");
    }
  }

  @PreDestroy
  void stopDelivery() {
    delivery.shutdownNow();
  }

  @GetMapping("/api/auth/recovery/config")
  Map<String, Boolean> config() {
    return Map.of("enabled", mail != null && !from.isBlank() && !origin.isBlank());
  }

  @PostMapping("/api/auth/email")
  Map<String, String> requestVerification(@RequestBody JsonNode body, HttpServletRequest r) {
    requireEnabled(r);
    Input.fields(body, "email", "password");
    String email = email(body);
    String header = r.getHeader("Authorization");
    var identity = sessions.auth(header);
    if (!identity.role().equals("USER")) throw new Fault(403, "FORBIDDEN");
    long id = identity.userId();
    sessions.limit("verify-email:" + id, 5);
    sessions.limit("verify-destination:" + Cache.hash(email), 5);
    String password = Sessions.loginPassword(body);
    String token = store.transaction(() -> {
      var user = store.one("SELECT password_hash FROM users WHERE id=? FOR UPDATE", id);
      sessions.auth(header);
      sessions.verifyPassword(user, password);
      return issue(id, email, VERIFY);
    });
    enqueue(() -> send(email, "验证商城邮箱", "/account/verify/", token));
    return Map.of("status", "ACCEPTED");
  }

  @PostMapping("/api/auth/recovery")
  Map<String, String> requestReset(@RequestBody JsonNode body, HttpServletRequest r) {
    requireEnabled(r);
    Input.fields(body, "email");
    String email = email(body);
    sessions.limit("reset-ip:" + Cache.hash(r.getRemoteAddr()), 20);
    sessions.limit("reset-email:" + Cache.hash(email), 5);
    // 查询账号及发送都在后台处理，HTTP 响应不暴露账号是否存在。
    enqueue(() -> {
      String token = store.transaction(() -> {
        var user = store.one("SELECT id FROM users WHERE recovery_email=? AND role='USER' "
            + "AND enabled=TRUE FOR UPDATE", email);
        return user == null ? null : issue(Store.number(user, "id"), email, RESET);
      });
      if (token != null) send(email, "重置商城密码", "/account/reset/", token);
    });
    return Map.of("status", "ACCEPTED");
  }

  @PostMapping("/api/auth/email/confirm")
  Map<String, String> confirmEmail(@RequestBody JsonNode body, HttpServletRequest r) {
    requireEnabled(r);
    Input.fields(body, "token");
    String digest = digest(body);
    consume(digest, VERIFY, (id, email) -> {
      store.db.update("UPDATE users SET recovery_email=? WHERE id=?", email, id);
      store.db.update("DELETE FROM account_mail_tokens WHERE user_id=?", id);
    });
    return Map.of("status", "EMAIL_VERIFIED");
  }

  @PostMapping("/api/auth/recovery/complete")
  Map<String, String> completeReset(@RequestBody JsonNode body, HttpServletRequest r) {
    requireEnabled(r);
    Input.fields(body, "token", "newPassword");
    String digest = digest(body);
    String password = Sessions.password(body, "newPassword");
    sessions.limit("reset-complete:" + Cache.hash(r.getRemoteAddr()), 20);
    consume(digest, RESET, (id, email) -> sessions.replacePassword(id, password));
    return Map.of("status", "PASSWORD_CHANGED");
  }

  private interface TokenAction {
    void apply(long userId, String email);
  }

  private void consume(String digest, String purpose, TokenAction action) {
    var candidate = store.one("SELECT user_id FROM account_mail_tokens WHERE digest=? AND purpose=?",
        digest, purpose);
    if (candidate == null) throw invalidLink();
    long id = Store.number(candidate, "user_id");
    store.transaction(() -> {
      var user = store.one("SELECT role,enabled,recovery_email FROM users WHERE id=? FOR UPDATE", id);
      var token = store.one("SELECT email,expires_at_ms FROM account_mail_tokens "
          + "WHERE user_id=? AND purpose=? AND digest=? FOR UPDATE", id, purpose, digest);
      if (user == null || !user.get("role").equals("USER") || !Store.flag(user, "enabled")
          || token == null || Store.number(token, "expires_at_ms") <= store.now())
        throw invalidLink();
      String email = token.get("email").toString();
      if (purpose.equals(RESET) && !email.equals(user.get("recovery_email"))) throw invalidLink();
      action.apply(id, email);
      store.db.update("DELETE FROM account_mail_tokens WHERE user_id=? AND purpose=?", id, purpose);
      return null;
    });
  }

  private String issue(long userId, String email, String purpose) {
    byte[] bytes = new byte[32];
    random.nextBytes(bytes);
    String token = HexFormat.of().formatHex(bytes);
    long expires = store.now() + TimeUnit.MINUTES.toMillis(15);
    String digest = Cache.hash(token);
    store.db.update("INSERT INTO account_mail_tokens(user_id,purpose,digest,email,expires_at_ms) "
        + "VALUES(?,?,?,?,?) ON DUPLICATE KEY UPDATE digest=?,email=?,expires_at_ms=?",
        userId, purpose, digest, email, expires, digest, email, expires);
    return token;
  }

  private void enqueue(Runnable job) {
    try {
      delivery.execute(() -> {
        try { job.run(); }
        catch (RuntimeException failure) {
          // 不输出地址、链接或含 SMTP 内容的异常对象。
          System.err.println("account mail delivery failed: " + failure.getClass().getSimpleName());
        }
      });
    } catch (java.util.concurrent.RejectedExecutionException full) {
      throw new Fault(503, "RECOVERY_UNAVAILABLE");
    }
  }

  private void send(String email, String title, String path, String token) {
    SimpleMailMessage message = new SimpleMailMessage();
    message.setFrom(from);
    message.setTo(email);
    message.setSubject(title);
    message.setText("请在 15 分钟内打开链接完成操作。\n" + origin + "/#" + path + token);
    mail.send(message);
  }

  private void requireEnabled(HttpServletRequest r) {
    if (!r.isSecure() || !config().get("enabled"))
      throw new Fault(503, "RECOVERY_UNAVAILABLE");
  }

  private static String digest(JsonNode body) {
    String token = Input.text(body, "token", 64, 64);
    if (!token.matches("[0-9a-f]{64}")) throw invalidLink();
    return Cache.hash(token);
  }

  private static String email(JsonNode body) {
    String email = Input.text(body, "email", 5, 254).toLowerCase(java.util.Locale.ROOT);
    try {
      var parsed = new jakarta.mail.internet.InternetAddress(email, true);
      parsed.validate();
      if (!email.equals(parsed.getAddress()) || !email.matches("[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-z0-9.-]+\\.[a-z0-9]+"))
        throw new IllegalArgumentException();
    } catch (jakarta.mail.internet.AddressException | IllegalArgumentException invalid) {
      throw new Fault(400, "INVALID_ARGUMENT");
    }
    return email;
  }

  private static Fault invalidLink() {
    return new Fault(400, "INVALID_RECOVERY_LINK");
  }
}