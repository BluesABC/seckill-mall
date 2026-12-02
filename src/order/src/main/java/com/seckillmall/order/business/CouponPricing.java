package com.seckillmall.order.business;

import java.math.BigInteger;
import java.util.*;

/** 优惠金额纯计算：整数分、适用商品门槛、稳定尾差及最低一分实付。 */
public final class CouponPricing {
  private CouponPricing() {}
  /** eligible由服务端商品/分类规则匹配产生，不接受客户端直接声明。 */
  public record Line(long skuId, long amountFen, boolean eligible) {}
  public record Quote(long goodsAmountFen, long eligibleAmountFen, long discountFen,
                      long payableAmountFen, Map<Long, Long> allocations) {}

  /**
   * 按适用明细比例向下取整后，按skuId升序分配不足一分的尾差。
   * 调用方仍须验证券归属、有效期及锁定状态；此处不产生任何业务写入。
   */
  public static Quote quote(List<Line> lines, long thresholdFen, long faceFen) {
    if (lines == null || lines.isEmpty() || thresholdFen < 0 || faceFen <= 0)
      throw new Fault(400, "INVALID_COUPON_AMOUNT");
    TreeMap<Long, Line> sorted = new TreeMap<>();
    long total = 0, eligible = 0;
    try {
      for (Line line : lines) {
        if (line == null || line.skuId() <= 0 || line.amountFen() <= 0
            || sorted.putIfAbsent(line.skuId(), line) != null)
          throw new Fault(400, "INVALID_COUPON_ITEMS");
        total = Math.addExact(total, line.amountFen());
        if (line.eligible()) eligible = Math.addExact(eligible, line.amountFen());
      }
    } catch (ArithmeticException overflow) {
      throw new Fault(400, "AMOUNT_OVERFLOW");
    }
    if (eligible == 0) throw new Fault(409, "COUPON_SCOPE_MISMATCH");
    if (eligible < thresholdFen) throw new Fault(409, "COUPON_THRESHOLD_NOT_MET");
    long discount = Math.min(faceFen, Math.min(eligible, total - 1));
    LinkedHashMap<Long, Long> allocations = new LinkedHashMap<>();
    long allocated = 0;
    for (Line line : sorted.values()) {
      long value = line.eligible()
          ? BigInteger.valueOf(discount).multiply(BigInteger.valueOf(line.amountFen()))
              .divide(BigInteger.valueOf(eligible)).longValueExact() : 0;
      allocations.put(line.skuId(), value); allocated += value;
    }
    long remainder = discount - allocated;
    for (Line line : sorted.values()) {
      if (remainder == 0) break;
      long value = allocations.get(line.skuId());
      if (line.eligible() && value < line.amountFen()) {
        allocations.put(line.skuId(), value + 1); remainder--;
      }
    }
    if (remainder != 0) throw new IllegalStateException("COUPON_ALLOCATION_INVARIANT");
    return new Quote(total, eligible, discount, total - discount,
                     Collections.unmodifiableMap(allocations));
  }
}
