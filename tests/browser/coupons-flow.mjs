/**
 * 优惠券用户旅程回归：注册新用户→领券中心公开领取→限量抢券→钱包→结算用券。
 *
 * 用于已部署商城（本机 18080 或隔离栈）的真实浏览器验证：券的领取入口分别走 Java
 * （PUBLIC/定向）与 C++（FLASH 抢券），因此能同时覆盖两条发放链路；金额事实仍以
 * 服务端结算响应为准，脚本只读取结果，不构造优惠金额。
 *
 * 运行：source scripts/env-wsl.sh; MALL_WEB_ORIGIN=http://127.0.0.1:18080 \
 *   node tests/browser/coupons-flow.mjs
 *
 * 前置：栈内已有可领取的公开活动（scripts/seed-coupons-demo.py）与在售有库存鞋款。
 */
import { chromium } from "../../build/wsl/browser/node_modules/@playwright/test/index.mjs";
import assert from "node:assert/strict";
import { mkdir, writeFile } from "node:fs/promises";

const origin = (process.env.MALL_WEB_ORIGIN || "").replace(/\/+$/, "");
if (!origin) {
  console.error("需要 MALL_WEB_ORIGIN");
  process.exit(2);
}
const report = process.env.MALL_UI_REPORT || "tests/reports/wsl/coupons-flow";
await mkdir(report, { recursive: true });
const username = "ui_coupon_" + Date.now().toString(36);
const password = "UiCouponPass2026!";
const checks = [];
const check = (name) => {
  checks.push(name);
  console.log("PASS", name);
};
const browser = await chromium.launch({ args: ["--no-sandbox"] });
let failed = false;
try {
  const context = await browser.newContext({
    viewport: { width: 1440, height: 1000 },
    locale: "zh-CN",
    reducedMotion: "reduce",
  });
  const page = await context.newPage();
  const pageErrors = [];
  page.on("pageerror", (e) => pageErrors.push(e.message));

  // 新用户走真实注册，验证“新用户也能领券”而不是只测既有账号。
  await page.goto(origin + "/", { waitUntil: "load" });
  await page.getByRole("button", { name: "登录 / 注册", exact: true }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByRole("button", { name: /创建账号/ }).click();
  await dialog.getByLabel("用户名", { exact: true }).fill(username);
  await dialog.getByLabel("密码", { exact: true }).fill(password);
  const registered = page.waitForResponse((r) => new URL(r.url()).pathname === "/api/auth/login");
  await dialog.getByRole("button", { name: /创建并登录/ }).click();
  assert.equal((await registered).status(), 200, "注册并登录应成功");
  await dialog.waitFor({ state: "hidden", timeout: 15000 });
  check("新用户注册登录");

  await page.goto(origin + "/#/shop/coupons/center");
  const publicRow = page.locator("article", { hasText: "满 300 减 50" }).first();
  await publicRow.waitFor({ timeout: 20000 });
  const publicClaim = page.waitForResponse(
    (r) => /\/api\/coupons\/campaigns\/\d+\/claims$/.test(new URL(r.url()).pathname),
  );
  await publicRow.getByRole("button", { name: "立即领取" }).click();
  assert.equal((await publicClaim).status(), 200, "公开领取应返回200");
  await publicRow.getByText("已到账").first().waitFor({ timeout: 20000 });
  check("公开活动领取到账");

  const flashRow = page.locator("article", { hasText: "限时抢券" }).first();
  await flashRow.waitFor({ timeout: 20000 });
  const flashClaim = page.waitForResponse(
    (r) => new URL(r.url()).pathname === "/api/seckill/coupons/claim",
  );
  await flashRow.getByRole("button", { name: "限量抢券" }).click();
  const accepted = await flashClaim;
  assert.ok([200, 202].includes(accepted.status()), "抢券应返回200/202受理");
  // 抢券是异步发放：必须用同一requestId查询到账，不能凭受理宣称成功。
  await flashRow.getByRole("button", { name: "查询到账" }).click();
  for (let attempt = 0; attempt < 15; attempt++) {
    const text = await flashRow.innerText();
    if (text.includes("已到账") || text.includes("领取失败")) break;
    await page.waitForTimeout(2000);
    await flashRow.getByRole("button", { name: "查询到账" }).click();
  }
  assert.ok((await flashRow.innerText()).includes("已到账"), "抢券应在轮询后可查到账");
  check("限量抢券异步到账");
  await page.screenshot({ path: `${report}/coupon-center.png`, fullPage: true });

  await page.goto(origin + "/#/shop/coupons/wallet");
  await page.locator("article.coupon-row").first().waitFor({ timeout: 20000 });
  const walletText = await page.locator("section.coupon-wallet").innerText();
  assert.ok(walletText.includes("待使用"), "钱包应显示待使用券");
  assert.ok(walletText.includes("满 300 减 50"), "钱包应包含刚领取的公开券");
  check("我的优惠券可见");

  // 结算用券：新用户先通过页面建立收货地址，再加购结算；金额以服务端响应为准。
  await page.goto(origin + "/#/shop/addresses");
  await page.getByLabel("收货人", { exact: true }).fill("券测试用户");
  await page.getByLabel("联系电话", { exact: true }).fill("13800000000");
  await page.getByLabel("完整收货地址", { exact: true }).fill("上海市演示路 88 号 6 楼");
  await page.getByRole("button", { name: "保存地址", exact: true }).click();
  await page.getByText("上海市演示路 88 号 6 楼").first().waitFor({ timeout: 20000 });
  check("新建收货地址");

  const catalog = await (await page.request.get(origin + "/api/goods/catalog")).json();
  const target = (catalog.items || []).find((g) => g.sizeEu && Number(g.unallocatedStock) > 0);
  assert.ok(target, "需要至少一个有库存的尺码SKU");
  await page.goto(`${origin}/#/product/${target.goodsId}/${target.skuId}`);
  await page.locator(".size-grid button").first().waitFor({ timeout: 20000 });
  await page.getByRole("button", { name: `尺码 ${target.sizeEu}`, exact: true }).click();
  const saved = page.waitForResponse(
    (r) => new URL(r.url()).pathname === "/api/shop/cart" && r.request().method() === "PUT",
  );
  await page.getByRole("button", { name: "加入购物车", exact: true }).click();
  assert.equal((await saved).status(), 200, "加购应返回200");

  await page.goto(origin + "/#/shop/cart");
  await page.locator("#checkout-address").waitFor();
  // 地址异步加载：关闭状态下的<option>不算"可见"，因此按attached等待真实选项。
  await page
    .locator("#checkout-address option")
    .nth(1)
    .waitFor({ state: "attached", timeout: 20000 });
  await page.locator("#checkout-address").selectOption({ index: 1 });
  // 推荐券自动选中；摘要出现“优惠券抵扣”才算真的应用了券。
  await page.getByText("优惠券抵扣").first().waitFor({ timeout: 20000 });
  const created = page.waitForResponse((r) => new URL(r.url()).pathname === "/api/shop/checkout");
  await page.getByRole("button", { name: /提交订单/ }).click();
  const response = await created;
  assert.equal(response.status(), 200, "用券结算应成功");
  const order = await response.json();
  assert.ok(Number(order.coupon_discount_fen) > 0, "订单应记录券优惠");
  assert.equal(
    Number(order.amount_fen),
    Number(order.goods_amount_fen) - Number(order.coupon_discount_fen),
    "应付金额应等于商品金额减券优惠",
  );
  check(`结算用券减 ${Number(order.coupon_discount_fen) / 100} 元`);

  await page.goto(origin + "/#/shop/coupons/wallet");
  await page.locator("article.coupon-row").first().waitFor({ timeout: 20000 });
  assert.ok(
    (await page.locator("section.coupon-wallet").innerText()).includes("待支付订单占用中"),
    "建单后券应显示为订单占用",
  );
  check("用券后券状态为订单占用");
  await page.screenshot({ path: `${report}/coupon-wallet.png`, fullPage: true });

  assert.deepEqual(pageErrors, [], "页面不应有未捕获脚本错误");
  check("无未捕获脚本错误");
  await writeFile(
    `${report}/result.json`,
    JSON.stringify(
      {
        origin,
        username,
        checks,
        order: {
          id: order.id,
          goodsAmountFen: order.goods_amount_fen,
          couponDiscountFen: order.coupon_discount_fen,
          amountFen: order.amount_fen,
        },
        pageErrors,
        at: new Date().toISOString(),
      },
      null,
      2,
    ),
    "utf8",
  );
} catch (error) {
  failed = true;
  console.error("FAIL", error.message);
  await writeFile(
    `${report}/result.json`,
    JSON.stringify({ origin, checks, error: String(error.message), at: new Date().toISOString() }, null, 2),
    "utf8",
  );
} finally {
  await browser.close();
}
console.log(`${checks.length} checks passed`);
process.exit(failed ? 1 : 0);
