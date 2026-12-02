package com.seckillmall.order.business;

import com.fasterxml.jackson.databind.JsonNode;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.util.*;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;

/**
 * 用户注册、登录、会话验证及管理员管理；密码存bcrypt哈希，Redis会话键存token摘要。
 *
 * <p>业务链路与阅读顺序见 docs/CODE-READING.md。
 */
public final class Sessions {
  public record Identity(long userId, String role) {
    public void admin() {
      if (!role.equals("ADMIN"))
        throw new Fault(403, "FORBIDDEN");
    }
  }
  private final Store store;
  private final Cache cache;
  private final AdminMfa mfa;
  private final BCryptPasswordEncoder passwords = new BCryptPasswordEncoder(10);
  private final SecureRandom random = new SecureRandom();
  private final String dummy = passwords.encode("not-an-account-password");
  Sessions(Store store, Cache cache, AdminMfa mfa) {
    this.store = store;
    this.cache = cache;
    this.mfa = mfa;
  }
  /**
   * 注册坚持12字符最低密码及bcrypt 72字节限制，注册限流与登录分开。
   */
  public Map<String, Object> register(JsonNode body, String ip) {
    Input.fields(body, "username", "password");
    String name = name(body), password = password(body, "password");
    limit("register:" + Cache.hash(ip), 15);
    String encoded = passwords.encode(password);
    long id = store.insert("INSERT INTO users(username,password_hash,created_at_ms) VALUES(?,?,?)",
        name, encoded, store.now());
    return Map.of("userId", Long.toString(id), "username", name, "role", "USER");
  }
  /**
   * 登录按IP和用户名双重限流；未知账号也运行bcrypt匹配，减少明显时间差。
   */
  public Map<String, Object> login(JsonNode body, String ip) {
    final String code;
    if (body != null && body.has("mfaCode")) {
      Input.fields(body, "username", "password", "mfaCode");
      code = Input.text(body, "mfaCode", 6, 24);
    } else {
      Input.fields(body, "username", "password");
      code = null;
    }
    String name = name(body), password = loginPassword(body);
    limit("login-ip:" + Cache.hash(ip), 80);
    limit("login-user:" + Cache.hash(name.toLowerCase(Locale.ROOT)), 30);
    return store.transaction(() -> {
      Map<String, Object> user = store.one("SELECT * FROM users WHERE username=? FOR UPDATE", name);
      boolean valid =
          passwords.matches(password, user == null ? dummy : user.get("password_hash").toString());
      if (user == null || !valid || !Store.flag(user, "enabled"))
        throw new Fault(401, "UNAUTHENTICATED");
      long id = Store.number(user, "id"), expires = store.now() + 7200000;
      if (user.get("role").equals("ADMIN")) {
        mfa.check(id, code);
        mfa.audit(id, "LOGIN_SUCCEEDED");
      }
      return issueSession(id, user.get("role").toString(), expires);
    });
  }
  // 调用方须持有用户行锁并已验证身份。
  Map<String, Object> issueSession(long id, String role, long expires) {
    byte[] bytes = new byte[32];
    random.nextBytes(bytes);
    String token = HexFormat.of().formatHex(bytes), digest = Cache.hash(token);
    String script = "redis.call('HSET',KEYS[1],'userId',ARGV[1],'role',ARGV[2],'expiresAtMs',"
                + "ARGV[3]);redis.call('PEXPIREAT',KEYS[1],ARGV[3]);redis.call('SADD',ARGV[4]"
                + ",ARGV[5]);redis.call('PEXPIREAT',ARGV[4],ARGV[3]);return {'CREATED'}";
    cache.eval(script, cache.prefix + ":session:" + digest, Long.toString(id),
        role, Long.toString(expires),
        cache.prefix + ":user-sessions:" + id, digest);
    return Map.of("token", token, "expiresAtMs", Long.toString(expires), "userId",
        Long.toString(id), "role", role);
  }
  /**
   * 从摘要会话取身份并复查数据库启用状态/角色，不能相信客户端传来的userId。
   */
  public Identity auth(String authorization) {
    return authDigest(Cache.hash(token(authorization)));
  }

  Identity authDigest(String digest) {
    Map<Object, Object> session =
        cache.redis.opsForHash().entries(cache.prefix + ":session:" + digest);
    if (session.isEmpty())
      throw new Fault(401, "UNAUTHENTICATED");
    try {
      long id = Input.id(session.get("userId").toString()),
           expires = Long.parseLong(session.get("expiresAtMs").toString());
      Map<String, Object> user = store.one("SELECT role,enabled FROM users WHERE id=?", id);
      if (expires <= store.now() || user == null || !Store.flag(user, "enabled")
          || !user.get("role").equals(session.get("role")))
        throw new Fault(401, "UNAUTHENTICATED");
      return new Identity(id, user.get("role").toString());
    } catch (NullPointerException | NumberFormatException e) {
      throw new Fault(401, "UNAUTHENTICATED");
    }
  }
  public void logout(String authorization) {
    cache.redis.delete(cache.prefix + ":session:" + Cache.hash(token(authorization)));
  }
  /** 与登录共用用户行锁，撤销期间的新登录须等待。 */
  public void logoutAll(String authorization) {
    long id = auth(authorization).userId();
    store.transaction(() -> {
      store.one("SELECT id FROM users WHERE id=? FOR UPDATE", id);
      auth(authorization);
      revokeAll(id);
      return null;
    });
  }

  /** 验证当前密码，先撤销全部会话，再提交新密码摘要。 */
  public void changePassword(String authorization, JsonNode body) {
    Input.fields(body, "password", "newPassword");
    String current = loginPassword(body);
    String replacement = password(body, "newPassword");
    if (current.equals(replacement))
      throw new Fault(400, "PASSWORD_UNCHANGED");
    long id = auth(authorization).userId();
    limit("change-password:" + id, 10);
    store.transaction(() -> {
      var user = store.one("SELECT password_hash,role FROM users WHERE id=? FOR UPDATE", id);
      auth(authorization);
      verifyPassword(user, current);
      replacePassword(id, replacement);
      if ("ADMIN".equals(user.get("role"))) mfa.audit(id, "PASSWORD_CHANGED");
      return null;
    });
  }

  void verifyPassword(Map<String, Object> user, String current) {
    if (user == null || !passwords.matches(current, user.get("password_hash").toString()))
      throw new Fault(403, "CURRENT_PASSWORD_INVALID");
  }

  /** 调用方持有用户行锁，改密同时作废已发出的验证和找回链接。 */
  void replacePassword(long id, String replacement) {
    String hash = passwords.encode(replacement);
    revokeAll(id);
    store.db.update("UPDATE users SET password_hash=? WHERE id=?", hash, id);
    store.db.update("DELETE FROM account_mail_tokens WHERE user_id=?", id);
  }

  Map<String, Object> mfaStatus(String authorization) {
    var identity = auth(authorization);
    identity.admin();
    return mfa.status(identity.userId());
  }

  Object enrollMfa(String authorization, JsonNode body, boolean confirm) {
    if (confirm) Input.fields(body, "password", "code");
    else Input.fields(body, "password");
    var identity = auth(authorization);
    identity.admin();
    long id = identity.userId();
    limit("mfa-enrollment:" + id, 12);
    String password = loginPassword(body);
    return store.transaction(() -> {
      var user = store.one("SELECT password_hash FROM users WHERE id=? FOR UPDATE", id);
      auth(authorization).admin();
      verifyPassword(user, password);
      if (!confirm) return Map.of("secret", mfa.begin(id));
      var codes = mfa.confirm(id, Input.text(body, "code", 6, 6));
      revokeAll(id);
      return Map.of("recoveryCodes", codes);
    });
  }

  private void revokeAll(long user) {
    cache.eval(
        "local hashes=redis.call('SMEMBERS',KEYS[1]);for _,h in ipairs(hashes) do "
        + "redis.call('DEL',ARGV[1]..h) end;redis.call('DEL',KEYS[1]);return {'REVOKED'}",
        cache.prefix + ":user-sessions:" + user, cache.prefix + ":session:");
  }
  /**
   * 管理员禁用用户时撤销已索引会话；禁止管理员禁用自己。
   */
  public void enable(Identity admin, long user, boolean enabled) {
    admin.admin();
    if (user == admin.userId() && !enabled)
      throw new Fault(409, "SELF_DISABLE_FORBIDDEN");
    store.transaction(() -> {
      if (store.one("SELECT id FROM users WHERE id=? FOR UPDATE", user) == null)
        throw new Fault(404, "NOT_FOUND");
      if (!enabled)
        revokeAll(user);
      store.db.update("UPDATE users SET enabled=? WHERE id=?", enabled, user);
      mfa.audit(admin.userId(), enabled ? "USER_ENABLED" : "USER_DISABLED");
      return null;
    });
  }
  /**
   * 仅首次创建管理员；已有ADMIN不会因修改环境变量自动重置密码。
   */
  public void bootstrap() {
    String name = System.getenv("MALL_ADMIN_USERNAME"),
           password = System.getenv("MALL_ADMIN_PASSWORD");
    if (name == null && password == null)
      return;
    if (name == null || !name.matches("[A-Za-z0-9_-]{3,64}") || password == null
        || password.length() < 12 || password.getBytes(StandardCharsets.UTF_8).length > 72)
      throw new IllegalArgumentException("Invalid admin bootstrap configuration");
    store.transaction(() -> {
      var existing = store.one("SELECT role FROM users WHERE username=? FOR UPDATE", name);
      if (existing != null) {
        if (!existing.get("role").equals("ADMIN"))
          throw new IllegalStateException("Admin username already used");
        return null;
      }
      store.db.update(
          "INSERT INTO users(username,password_hash,role,created_at_ms) VALUES(?,?,'ADMIN',?)",
          name, passwords.encode(password), store.now());
      return null;
    });
  }
  void limit(String key, int maximum) {
    var reply = cache.eval("local n=redis.call('INCR',KEYS[1]);if n==1 then "
                           + "redis.call('PEXPIRE',KEYS[1],600000) end;return {tostring(n)}",
        cache.prefix + ":auth-limit:" + key);
    if (Integer.parseInt(reply.get(0)) > maximum)
      throw new Fault(429, "RATE_LIMITED");
  }
  private static String token(String header) {
    if (header == null || !header.matches("Bearer [0-9a-f]{64}"))
      throw new Fault(401, "UNAUTHENTICATED");
    return header.substring(7);
  }
  private static String name(JsonNode b) {
    String n = Input.text(b, "username", 3, 64);
    if (!n.matches("[A-Za-z0-9_-]+"))
      throw new Fault(400, "INVALID_ARGUMENT");
    return n;
  }
  static String password(JsonNode b, String field) {
    String p = Input.text(b, field, 12, 72);
    if (p.getBytes(StandardCharsets.UTF_8).length > 72)
      throw new Fault(400, "INVALID_ARGUMENT");
    return p;
  }
  /**
   * 登录允许已有短密码账号验证；这不放宽新注册及首次管理员配置要求。
   */
  static String loginPassword(JsonNode b) {
    String p = Input.text(b, "password", 1, 72);
    if (p.getBytes(StandardCharsets.UTF_8).length > 72)
      throw new Fault(400, "INVALID_ARGUMENT");
    return p;
  }
}
