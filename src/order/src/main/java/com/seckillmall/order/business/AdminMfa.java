package com.seckillmall.order.business;

import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.*;
import javax.crypto.Cipher;
import javax.crypto.Mac;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;

/** 管理员 TOTP 配置、重放防护及一次性恢复码。 */
final class AdminMfa {
  private static final String BASE32 = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
  private final Store store;
  private final SecretKeySpec key;
  private final SecureRandom random = new SecureRandom();

  AdminMfa(Store store, String encodedKey) {
    this.store = store;
    byte[] bytes = encodedKey.isBlank() ? new byte[0] : Base64.getDecoder().decode(encodedKey);
    if (bytes.length != 0 && bytes.length != 32)
      throw new IllegalArgumentException("MFA encryption key must contain 32 bytes");
    key = bytes.length == 0 ? null : new SecretKeySpec(bytes, "AES");
  }

  boolean configured() {
    return key != null;
  }

  Map<String, Object> status(long id) {
    var factor = factor(id);
    return Map.of("available", configured(), "enabled", factor != null && Store.flag(factor, "enabled"));
  }

  private Map<String, Object> factor(long id) {
    return store.one("SELECT secret,enabled,last_step,pending_until_ms FROM admin_mfa WHERE user_id=?", id);
  }

  String begin(long id) {
    requireKey();
    var row = factor(id);
    if (row != null && Store.flag(row, "enabled")) throw new Fault(409, "MFA_ALREADY_ENABLED");
    byte[] secret = random.generateSeed(20);
    byte[] encrypted = seal(id, secret);
    long expiry = store.now() + 600000;
    store.db.update("INSERT INTO admin_mfa(user_id,secret,pending_until_ms) VALUES(?,?,?) "
        + "ON DUPLICATE KEY UPDATE secret=?,pending_until_ms=?", id, encrypted, expiry, encrypted, expiry);
    return base32(secret);
  }

  List<String> confirm(long id, String code) {
    requireKey();
    var row = factor(id);
    if (row == null || Store.flag(row, "enabled") || Store.number(row, "pending_until_ms") <= store.now())
      throw new Fault(409, "MFA_ENROLLMENT_INVALID");
    long step = match(open(id, (byte[]) row.get("secret")), code, -1);
    store.db.update("UPDATE admin_mfa SET enabled=TRUE,last_step=?,pending_until_ms=0 WHERE user_id=?",
        step, id);
    List<String> codes = new ArrayList<>();
    for (int i = 0; i < 8; i++) {
      String recovery = HexFormat.of().formatHex(random.generateSeed(12));
      store.db.update("INSERT INTO admin_mfa_recovery(user_id,digest) VALUES(?,?)", id, Cache.hash(recovery));
      codes.add(recovery);
    }
    audit(id, "MFA_ENABLED");
    return codes;
  }

  /** 登录、登记和恢复码核销均持有同一个用户行锁。 */
  void check(long id, String code) {
    var row = factor(id);
    if (row == null || !Store.flag(row, "enabled")) return;
    requireKey();
    if (code == null) throw new Fault(409, "MFA_REQUIRED");
    if (code.matches("[0-9a-f]{24}")) {
      if (store.db.update("DELETE FROM admin_mfa_recovery WHERE user_id=? AND digest=?",
          id, Cache.hash(code)) != 1) throw new Fault(401, "MFA_INVALID");
      audit(id, "RECOVERY_CODE_USED");
      return;
    }
    long step = match(open(id, (byte[]) row.get("secret")), code, Store.number(row, "last_step"));
    store.db.update("UPDATE admin_mfa SET last_step=? WHERE user_id=?", step, id);
  }

  void audit(long id, String event) {
    store.db.update("INSERT INTO admin_auth_audit(user_id,event,created_at_ms) VALUES(?,?,?)",
        id, event, store.now());
  }

  private long match(byte[] secret, String code, long lastStep) {
    if (code.matches("[0-9]{6}")) {
      long current = store.now() / 30000;
      for (long step = current + 1; step >= current - 1 && step > lastStep; step--) {
        if (MessageDigest.isEqual(totp(secret, step).getBytes(StandardCharsets.US_ASCII),
            code.getBytes(StandardCharsets.US_ASCII))) return step;
      }
    }
    throw new Fault(401, "MFA_INVALID");
  }

  static String totp(byte[] secret, long step) {
    try {
      Mac mac = Mac.getInstance("HmacSHA1");
      mac.init(new SecretKeySpec(secret, "HmacSHA1"));
      byte[] digest = mac.doFinal(ByteBuffer.allocate(Long.BYTES).putLong(step).array());
      int offset = digest[digest.length - 1] & 15;
      int number = ByteBuffer.wrap(digest, offset, Integer.BYTES).getInt() & Integer.MAX_VALUE;
      return String.format(Locale.ROOT, "%06d", number % 1000000);
    } catch (GeneralSecurityException e) {
      throw new IllegalStateException("TOTP unavailable", e);
    }
  }

  private byte[] seal(long id, byte[] secret) {
    byte[] nonce = random.generateSeed(12);
    byte[] ciphertext = crypt(Cipher.ENCRYPT_MODE, id, nonce, secret);
    return ByteBuffer.allocate(nonce.length + ciphertext.length).put(nonce).put(ciphertext).array();
  }

  private byte[] open(long id, byte[] packed) {
    return crypt(Cipher.DECRYPT_MODE, id, Arrays.copyOf(packed, 12), Arrays.copyOfRange(packed, 12, packed.length));
  }

  private byte[] crypt(int mode, long id, byte[] nonce, byte[] value) {
    try {
      Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
      cipher.init(mode, key, new GCMParameterSpec(128, nonce));
      cipher.updateAAD(ByteBuffer.allocate(Long.BYTES).putLong(id).array());
      return cipher.doFinal(value);
    } catch (GeneralSecurityException e) {
      throw new Fault(503, "MFA_UNAVAILABLE");
    }
  }

  private void requireKey() {
    if (!configured()) throw new Fault(503, "MFA_UNAVAILABLE");
  }

  private static String base32(byte[] bytes) {
    StringBuilder encoded = new StringBuilder();
    int buffer = 0, bits = 0;
    for (byte value : bytes) {
      buffer = (buffer << 8) | (value & 255);
      bits += 8;
      while (bits >= 5) {
        bits -= 5;
        encoded.append(BASE32.charAt((buffer >> bits) & 31));
      }
    }
    if (bits > 0) encoded.append(BASE32.charAt((buffer << (5 - bits)) & 31));
    return encoded.toString();
  }
}