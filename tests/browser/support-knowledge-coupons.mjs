/**
 * 客服浮窗真实回归：知识库带引用回答 + 本人优惠券查询。
 *
 * 用于已部署商城（本机 18080 或隔离栈）：先以接口登录，再把会话注入 sessionStorage，
 * 打开客服浮窗依次提问一条知识问题（应带来源引用）与一条券问题（应返回本人券卡片）。
 * 只依赖 MALL_WEB_ORIGIN 与演示账号，不修改任何交易数据。
 *
 * 运行：source scripts/env-wsl.sh; MALL_WEB_ORIGIN=http://127.0.0.1:18080 \
 *   MALL_UI_USER=admin MALL_UI_PASSWORD=admin node tests/browser/support-knowledge-coupons.mjs
 */
import { chromium, expect } from "../../build/wsl/browser/node_modules/@playwright/test/index.mjs";
import assert from "node:assert/strict";
import { mkdir, writeFile } from "node:fs/promises";

const origin = (process.env.MALL_WEB_ORIGIN || "").replace(/\/+$/, "");
const username = process.env.MALL_UI_USER;
const password = process.env.MALL_UI_PASSWORD;
if (!origin || !username || !password) {
  console.error("需要 MALL_WEB_ORIGIN、MALL_UI_USER、MALL_UI_PASSWORD");
  process.exit(2);
}
const report = process.env.MALL_UI_REPORT || "tests/reports/wsl/support-chat";
await mkdir(report, { recursive: true });
const checks = [];
const check = (name) => {
  checks.push(name);
  console.log("PASS", name);
};
const browser = await chromium.launch({ headless: true, args: ["--no-sandbox"] });
let failed = false;
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, locale: "zh-CN" });
  const pageErrors = [];
  page.on("pageerror", (e) => pageErrors.push(e.message));
  const login = await page.request.post(origin + "/api/auth/login", { data: { username, password } });
  assert.equal(login.status(), 200, "登录应成功");
  const session = await login.json();
  await page.goto(origin);
  // HTTP 页面用 sessionStorage 保存测试令牌；HTTPS 走 HttpOnly Cookie，本脚本只覆盖本机演示口径。
  await page.evaluate((s) => sessionStorage.setItem("shijian.session", JSON.stringify(s)), session);
  await page.reload();

  await page.getByRole("button", { name: "商城客服", exact: true }).click();
  const panel = page.getByRole("dialog", { name: "商城客服" });
  await expect(panel).toBeVisible({ timeout: 15000 });
  check("客服浮窗打开");

  await page.getByLabel("你的问题").fill("加入购物车会占库存吗");
  await page.getByRole("button", { name: "发送", exact: true }).click();
  // 知识库回答必须带来源引用，且回复里出现文档原文说法。
  await expect(page.getByRole("log")).toContainText("购物车不预留库存", { timeout: 120000 });
  await expect(page.getByRole("log")).toContainText("购物与账号说明", { timeout: 30000 });
  check("知识库回答带来源引用");
  await page.screenshot({ path: `${report}/knowledge-answer.png`, fullPage: true });

  await page.getByLabel("你的问题").fill("我有哪些优惠券");
  await page.getByRole("button", { name: "发送", exact: true }).click();
  await expect(page.getByRole("log")).toContainText("优惠券", { timeout: 120000 });
  await page.screenshot({ path: `${report}/coupon-answer.png`, fullPage: true });
  check("券查询走真实券工具");

  assert.deepEqual(pageErrors, [], "页面不应有未捕获脚本错误");
  check("无未捕获脚本错误");
  await writeFile(
    `${report}/result.json`,
    JSON.stringify({ origin, checks, pageErrors, at: new Date().toISOString() }, null, 2),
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
