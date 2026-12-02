package com.seckillmall.order.business;

import java.util.List;
import java.util.regex.Pattern;

/** 公开规则按条款检索，返回可展示的来源。商品硬条件单独交给目录查询。 */
final class SupportKnowledge {
  record Rule(String title, String answer, Pattern terms) {}
  record Query(String name, String category, String color, String size, long budget,
               boolean search, boolean cart) {}

  private static final Pattern CART = Pattern.compile("加入购物车|加到购物车|放进购物车|放到购物车|加购");
  private static final Pattern SIZE = Pattern.compile("(?<![0-9.])([0-9]{2}(?:\\.5)?)\\s*(?:码|号)");
  private static final Pattern BUDGET = Pattern.compile("([0-9]{1,7})(?:\\.([0-9]{1,2}))?\\s*元?\\s*(?:以内|以下|之内|内)|(?:预算|不超过|最多)\\s*([0-9]{1,7})(?:\\.([0-9]{1,2}))?");
  private static final List<Rule> RULES = List.of(
      rule("支付与超时规则", "待支付订单请在订单页显示的截止时间前付款。超时后系统会关闭订单。",
          "超时|没来得及付|多久不付|自动取消|付款期限|支付截止"),
      rule("订单取消与退款规则", "待支付订单可以取消。已支付订单请在本人订单页查看是否可以申请退款。",
          "退款|退钱|取消订单|订单取消"),
      rule("订单列表规则", "已取消、已退款或已完成的订单可从个人订单列表删除。",
          "删除订单|订单删除"),
      rule("秒杀参与规则", "秒杀需选择活动尺码和本人收货地址，完成验证码后提交。",
          "怎么抢|如何抢|验证码|抢购流程|秒杀资格"),
      rule("收货地址规则", "请在收货地址页面填写收货信息，秒杀提交前选择地址。",
          "收货地址|收货人|怎么填地址"),
      rule("支付方式规则", "请打开本人订单并选择去支付，支持的方式以收银台显示为准。",
          "怎么付|怎么支付|支付方式|收银台"));

  private static Rule rule(String title, String answer, String terms) {
    return new Rule(title, answer, Pattern.compile(terms));
  }

  static Rule retrieve(String text) {
    return RULES.stream().filter(rule -> rule.terms().matcher(text).find()).findFirst().orElse(null);
  }

  /** 仅显式追问沿用前一轮商品条件，规则及其他话题会结束这段筛选。 */
  static Query conversation(List<String> turns) {
    Query previous = null;
    for (String text : turns) {
      Query current = parse(text);
      if (retrieve(text) != null && !current.cart()) {
        previous = null;
        continue;
      }
      if (previous != null && refinement(text)) {
        current = new Query(current.name().isEmpty() ? previous.name() : current.name(),
            current.category().isEmpty() ? previous.category() : current.category(),
            current.color().isEmpty() ? previous.color() : current.color(),
            current.size().isEmpty() ? previous.size() : current.size(),
            current.budget() == 0 ? previous.budget() : current.budget(), true, current.cart());
      }
      previous = current.search() ? current : null;
    }
    return previous == null ? parse(turns.getLast()) : previous;
  }

  private static boolean refinement(String text) {
    return text.strip().matches("^(?:那|换成|改成|换个|再找|便宜一点|便宜点|预算再低一点|预算|不超过)(?s:.*)");
  }

  static Query parse(String text) {
    boolean cart = CART.matcher(text).find();
    var size = SIZE.matcher(text);
    String sizeValue = size.find() ? size.group(1) : "";
    var price = BUDGET.matcher(text);
    long budget = 0;
    if (price.find()) {
      String yuan = price.group(1) == null ? price.group(3) : price.group(1);
      String fraction = price.group(1) == null ? price.group(4) : price.group(2);
      budget = Long.parseLong(yuan) * 100 +
          (fraction == null ? 0 : Integer.parseInt(fraction) * (fraction.length() == 1 ? 10 : 1));
    }
    String category = text.matches(".*(?:跑步|跑鞋).*") ? "跑步" :
        List.of("篮球","休闲","训练").stream().filter(text::contains).findFirst().orElse("");
    var colors = Pattern.compile("([黑白红蓝绿灰粉棕紫黄橙])色").matcher(text);
    String color = colors.find() ? colors.group(1) : "";
    boolean search = cart || !sizeValue.isEmpty() || budget > 0 || !category.isEmpty()
        || !color.isEmpty() || text.matches(".*(?:有没有|推荐|找一下|查一下|有货).*");
    String name = CART.matcher(text).replaceAll("");
    name = SIZE.matcher(name).replaceAll("");
    name = BUDGET.matcher(name).replaceAll("")
        .replaceFirst("^(?:那|换成|改成|换个|再找|便宜一点|便宜点|预算再低一点)", "")
        .replaceFirst("(?:呢|可以吗|有没有)$", "").replaceAll(
        "[黑白红蓝绿灰粉棕紫黄橙]色|跑步鞋?|跑鞋|篮球鞋?|休闲鞋?|训练鞋?|有没有|推荐|找一下|查一下|有货|帮我|请|把|的那双|这双|一双|鞋子|购物车|的|[，。！？、？,!?]", " ").strip().replaceFirst("呢$", "").strip();
    return new Query(name.length() > 80 ? name.substring(0,80) : name,
        category,color,sizeValue,budget,search,cart);
  }
}
