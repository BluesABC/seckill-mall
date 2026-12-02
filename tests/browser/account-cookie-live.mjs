import assert from 'node:assert/strict';
import { chromium, expect } from '../../build/wsl/browser/node_modules/@playwright/test/index.mjs';

const base = process.env.SHOP_BASE_URL || 'https://127.0.0.1:18443';
const browser = await chromium.launch({ headless: true, args: ['--no-sandbox'] });
try {
  // TLS certificate trust and hostname are checked separately with curl --cacert.
  const context = await browser.newContext({ ignoreHTTPSErrors: true });
  const page = await context.newPage();
  await page.goto(base);
  await page.getByRole('button', { name: '登录 / 注册' }).click();
  const dialog = page.getByRole('dialog');
  await dialog.getByRole('button', { name: /创建账号/ }).click();
  await dialog.getByLabel('用户名', { exact: true }).fill('tls_test_' + Date.now());
  await dialog.getByLabel('密码', { exact: true }).fill('Cookie-test-only-2026');
  const loginReply = page.waitForResponse(r => new URL(r.url()).pathname === '/api/auth/login');
  await dialog.getByRole('button', { name: '创建并登录' }).click();
  const response = await loginReply;
  assert.equal(response.status(), 200);
  const session = await response.json();
  assert.equal(session.token, undefined);
  assert.match(session.browserSessionId, /^[0-9a-f]{32}$/);
  await expect(dialog).toBeHidden();
  const cookie = (await context.cookies()).find(c => c.name === '__Host-mall');
  assert.ok(cookie?.httpOnly && cookie.secure && cookie.sameSite === 'Strict' && cookie.path === '/');
  assert.ok(!(await page.evaluate(() => document.cookie)).includes('__Host-mall'));
  const headers = { 'X-Mall-Session': session.browserSessionId, 'X-Mall-Browser': '1' };
  assert.equal((await context.request.get(base + '/api/auth/me')).status(), 401);
  assert.equal((await context.request.get(base + '/api/auth/me', { headers })).status(), 200);
  const activities = await (await context.request.get(base + '/api/activities')).json();
  const activity = activities.items.find(item => item.status === 'ACTIVE');
  assert.ok(activity, 'Requires a seeded active campaign');
  const captcha = '/api/seckill/captcha?activityId=' + activity.activityId + '&skuId=' + activity.skuId;
  assert.equal((await context.request.get(base + captcha, { headers })).status(), 200);
  assert.equal((await context.request.post(base + '/api/auth/logout-all', {
    headers: { ...headers, Origin: 'https://invalid.example' },
  })).status(), 403);
  await page.reload();
  await page.getByRole('button', { name: '个人信息' }).click();
  await page.getByRole('button', { name: '退出所有设备' }).click();
  await expect(page.getByRole('button', { name: '登录 / 注册' })).toBeVisible();
  assert.ok(!(await context.cookies()).some(c => c.name === '__Host-mall'));
  assert.equal((await context.request.get(base + '/api/auth/me', { headers })).status(), 401);
  console.log('PASS HTTPS cookie, Java and C++ authentication, CSRF denial and cookie removal');
} finally {
  await browser.close();
}
