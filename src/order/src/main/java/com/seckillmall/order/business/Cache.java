package com.seckillmall.order.business;

import com.fasterxml.jackson.databind.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import org.springframework.data.redis.connection.ReturnType;
import org.springframework.data.redis.core.*;

/**
 * Java端Redis账本访问与Lua持久化确认；复用C++同一组Lua状态机。
 *
 * <p>业务链路与阅读顺序见 docs/CODE-READING.md。
 */
public final class Cache {
  public final StringRedisTemplate redis;
  public final ObjectMapper mapper;
  public final String prefix;
  private final Map<String, byte[]> scripts = new HashMap<>();
  Cache(StringRedisTemplate redis, ObjectMapper mapper, String prefix, String directory) {
    if (!prefix.matches("[A-Za-z0-9_-]{1,64}"))
      throw new IllegalArgumentException("Invalid prefix");
    this.redis = redis;
    this.mapper = mapper;
    this.prefix = prefix;
    for (String name : List.of("preload", "mark_request", "mark_order", "release", "coupon_result")) {
      try {
        scripts.put(name, Files.readAllBytes(Path.of(directory, name + ".lua")));
      } catch (Exception e) {
        throw new IllegalStateException("Missing Lua " + name, e);
      }
    }
  }
  /**
   * 构造活动+SKU账本键；花括号只规定此账本标签，不表示现有全局索引已支持Redis Cluster。
   */
  public String ledger(long a, long sku) {
    return prefix + ":{" + a + ":" + sku + "}:ledger";
  }
  public JsonNode json(String value) {
    try {
      return mapper.readTree(value);
    } catch (Exception e) {
      throw new Fault(400, "INVALID_ARGUMENT");
    }
  }
  public String encode(Object value) {
    try {
      return mapper.writeValueAsString(value);
    } catch (Exception e) {
      throw new IllegalStateException(e);
    }
  }
  public static String hash(String value) {
    try {
      return HexFormat.of().formatHex(
          MessageDigest.getInstance("SHA-256").digest(value.getBytes(StandardCharsets.UTF_8)));
    } catch (Exception e) {
      throw new IllegalStateException(e);
    }
  }
  public List<String> lua(String name, String key, String... args) {
    return eval(scripts.get(name), List.of(key), args);
  }
  public List<String> lua(String name, List<String> keys, String... args) {
    return eval(scripts.get(name), keys, args);
  }
  public List<String> eval(String script, String key, String... args) {
    return eval(script.getBytes(StandardCharsets.UTF_8), List.of(key), args);
  }
  /**
   * 同连接执行Lua与WAITAOF；包装器在同次EVAL写因果标记，连只读REPLAY也需持久确认。
   */
  private List<String> eval(byte[] script, List<String> keys, String... args) {
    return redis.execute((RedisCallback<List<String>>) connection -> {
      // Fence inside the same EVAL, including read-only replays. With
      // appendfsync=always a separate HSET otherwise forces another fsync and
      // network round trip for every mirrored state. Strip wrapper arguments
      // before calling the original script so its strict arity checks remain.
      String wrapped = "local fenceKey=table.remove(KEYS)\n"
          + "local fence=table.remove(ARGV)\nlocal function operation()\n"
          + new String(script, StandardCharsets.UTF_8)
          + "\nend\nlocal result=operation()\n"
          + "redis.call('HSET',fenceKey,'fence',fence)\nreturn result";
      byte[][] values = new byte[args.length + keys.size() + 2][];
      for (int i = 0; i < keys.size(); i++)
        values[i] = keys.get(i).getBytes(StandardCharsets.UTF_8);
      values[keys.size()] = (prefix + ":durability").getBytes(StandardCharsets.UTF_8);
      for (int i = 0; i < args.length; i++)
        values[keys.size() + 1 + i] = args[i].getBytes(StandardCharsets.UTF_8);
      values[values.length - 1] = UUID.randomUUID().toString().getBytes(StandardCharsets.UTF_8);
      List<?> result = connection.scriptingCommands().eval(
          wrapped.getBytes(StandardCharsets.UTF_8), ReturnType.MULTI, keys.size() + 1, values);
      org.springframework.data.redis.connection.RedisConnection raw = connection;
      if (raw
          instanceof org.springframework.data.redis.connection.DefaultStringRedisConnection strings)
        raw = strings.getDelegate();
      if (!(raw
              instanceof org.springframework.data.redis.connection.lettuce
                             .LettuceConnection lettuce))
        throw new IllegalStateException("Lettuce connection required");
      Object barrier = lettuce.execute("WAITAOF",
          new io.lettuce.core.output.ArrayOutput<>(io.lettuce.core.codec.ByteArrayCodec.INSTANCE),
          "1".getBytes(), "0".getBytes(), "2000".getBytes());
      if (!(barrier instanceof List<?> list) || list.isEmpty()
          || ((Number) list.get(0)).longValue() < 1)
        throw new Fault(503, "DEPENDENCY_UNAVAILABLE");
      return result.stream()
          .map(v
              -> v instanceof byte[] b ? new String(b, StandardCharsets.UTF_8) : String.valueOf(v))
          .toList();
    }, true);
  }
  /**
   * 读取单个用户/requestId预留记录，不扫描完整活动历史。
   */
  public JsonNode request(long a, long sku, long user, String request) {
    Object raw = redis.opsForHash().get(ledger(a, sku), "req:" + user + ":" + request);
    return raw == null ? null : json(raw.toString());
  }
}
