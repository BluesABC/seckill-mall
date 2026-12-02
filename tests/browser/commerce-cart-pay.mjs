/**
 * 普通商城购物车→结算→模拟支付的真实浏览器回归。
 *
 * 用途：在已部署的商城入口（本机 18080 或隔离栈）验证“加购→提交订单→模拟付款”整条
 * 用户路径，而不是只测接口。商品、地址、结算与支付全部走真实 HTTP；仅登录凭据由环境
 * 变量提供，脚本不写入任何账号或密码。
 *
 * 运行：source scripts/env-wsl.sh; \
 *   MALL_WEB_ORIGIN=http://127.0.0.1:18080 MALL_UI_USER=... MALL_UI_PASSWORD=... \
 *   node tests/browser/commerce-cart-pay.mjs
 */
import { chromium } from "../../build/wsl/browser/node_modules/@playwright/test/index.mjs";
import assert from "node:assert/strict";
import { mkdir, writeFile } from "node:fs/promises";

const origin = (process.env.MALL_WEB_ORIGIN || "").replace(/\/+$/, "");
const username = process.env.MALL_UI_USER;
const password = process.env.MALL_UI_PASSWORD;
if (!origin || !username || !password) {
  console.error("需要 MALL_WEB_ORIGIN、MALL_UI_USER、MALL_UI_PASSWORD");
  process.exit(2);
}
const report = process.env.MALL_UI_REPORT || "tests/reports/wsl/cart-pay";
await mkdir(report, { recursive: true });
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
  const consoleErrors = [];
  page.on("console", (m) => {
    if (m.type() === "error") consoleErrors.push(m.text());
  });

  // 首页必须先能渲染：先暴露静态资源/打包错误，再谈业务路径。
  await page.goto(origin + "/", { waitUntil: "load" });
  await page.locator("h1").first().waitFor({ timeout: 20000 });
  await page.locator("main, section").first().waitFor();
  check("首页渲染");

  await page.getByRole("button", { name: "登录 / 注册", exact: true }).click();
  const dialog = page.getByRole("dialog");
  await dialog.getByLabel("用户名", { exact: true }).fill(username);
  await dialog.getByLabel("密码", { exact: true }).fill(password);
  const loginResponse = page.waitForResponse(
    (r) => new URL(r.url()).pathname === "/api/auth/login",
  );
  await dialog.getByRole("button", { name: "登录", exact: true }).click();
  assert.equal((await loginResponse).status(), 200, "登录应返回200");
  await dialog.waitFor({ state: "hidden", timeout: 15000 });
  check("登录");

  // 深链接到具体SKU的鞋款页，避免依赖目录卡片的随机排序。
  const catalog = await (await page.request.get(origin + "/api/goods/catalog")).json();
  const target = (catalog.items || []).find((g) => g.sizeEu && Number(g.unallocatedStock) > 0);
  assert.ok(target, "目录需要至少一个有库存的尺码SKU");
  await page.goto(`${origin}/#/product/${target.goodsId}/${target.skuId}`);
  await page.locator(".size-grid button").first().waitFor({ timeout: 20000 });
  await page.getByRole("button", { name: `尺码 ${target.sizeEu}`, exact: true }).click();
  const cartSaved = page.waitForResponse(
    (r) => new URL(r.url()).pathname === "/api/shop/cart" && r.request().method() === "PUT",
  );
  await page.getByRole("button", { name: "加入购物车", exact: true }).click();
  assert.equal((await cartSaved).status(), 200, "加购应返回200");
  check("加入购物车");

  await page.goto(origin + "/#/shop/cart");
  await page.locator(".commerce-item h2").first().waitFor({ timeout: 20000 });
  const select = page.locator("#checkout-address");
  await select.waitFor();
  if (!(await select.inputValue()))
    await select.selectOption({ index: 1 });
  await page.screenshot({ path: `${report}/cart.png` });
  const created = page.waitForResponse(
    (r) => new URL(r.url()).pathname === "/api/shop/checkout",
  );
  await page.getByRole("button", { name: /提交订单/ }).click();
  const orderResponse = await created;
  assert.equal(orderResponse.status(), 200, "结算应返回200而不是依赖错误");
  await page.waitForURL(/#\/shop\/orders\//, { timeout: 20000 });
  check("提交订单");

  // 模拟收银台：方式选择→下一步→模拟已支付→查看订单。
  await page.getByRole("button", { name: "去支付", exact: true }).first().click();
  await page.getByRole("button", { name: "下一步", exact: true }).click();
  await page.getByRole("button", { name: "模拟已支付", exact: true }).click();
  await page.getByRole("button", { name: "查看订单", exact: true }).click();
  // 订单卡片状态徽标为权威展示；筛选下拉的隐藏 option 不算订单状态证据。
  await page.locator('.order-state[data-state="PAID"]').first().waitFor({ timeout: 20000 });
  await page.screenshot({ path: `${report}/order-paid.png`, fullPage: true });
  check("模拟支付后订单为已付款");

  assert.deepEqual(pageErrors, [], "页面不应有未捕获脚本错误");
  check("无未捕获脚本错误");
  await writeFile(
    `${report}/result.json`,
    JSON.stringify(
      { origin, checks, pageErrors, consoleErrors, at: new Date().toISOString() },
      null,
      2,
    ),
    "utf8",
  );
  if (consoleErrors.length) console.log("console errors:", consoleErrors.slice(0, 5));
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
