import assert from 'node:assert/strict';
import { chromium, expect } from '../../build/wsl/browser/node_modules/@playwright/test/index.mjs';

const base = process.env.SHOP_BASE_URL || 'https://127.0.0.1:18443';
const mailbox = process.env.TEST_MAILBOX_URL || 'http://127.0.0.1:18025';
const username = 'recover_' + Date.now();
const email = username + '@example.test';
const oldPassword = 'Recovery-test-original-2026';
const newPassword = 'Recovery-test-updated-2026';
const browser = await chromium.launch({ headless: true, args: ['--no-sandbox'] });
try {
  const context = await browser.newContext({ ignoreHTTPSErrors: true });
  const page = await context.newPage();
  const request = context.request;
  const post = (path, data) => request.post(base + path, { data });
  const login = password => post('/api/auth/login', { username, password });
  async function linkFor(path) {
    let link;
    await expect.poll(async () => {
      const result = await (await fetch(mailbox + '/api/v1/messages')).json();
      for (const entry of result.messages.filter(m => m.To.some(to => to.Address === email))) {
        const message = await (await fetch(mailbox + '/api/v1/message/' + entry.ID)).json();
        const pattern = new RegExp(base.replaceAll('.', '\\.') + '/#/account/' + path + '/[0-9a-f]{64}');
        link = message.Text.match(pattern)?.[0];
        if (link) break;
      }
      return Boolean(link);
    }, { timeout: 15000 }).toBe(true);
    return link;
  }
  assert.equal((await post('/api/auth/register', { username, password: oldPassword })).status(), 201);
  const existing = await (await login(oldPassword)).json();
  await page.goto(base);
  await page.getByRole('button', { name: '登录 / 注册' }).click();
  const dialog = page.getByRole('dialog');
  await dialog.getByLabel('用户名', { exact: true }).fill(username);
  await dialog.getByLabel('密码', { exact: true }).fill(oldPassword);
  await dialog.getByRole('button', { name: '登录', exact: true }).click();
  await expect(dialog).toBeHidden();
  await page.getByRole('button', { name: '个人信息' }).click();
  await page.getByRole('button', { name: '验证找回邮箱' }).click();
  const verify = page.getByRole('dialog', { name: '验证找回邮箱' });
  await verify.getByLabel('邮箱', { exact: true }).fill(email);
  await verify.getByLabel('当前密码').fill(oldPassword);
  const delivered = page.waitForResponse(r => new URL(r.url()).pathname === '/api/auth/email');
  await verify.getByRole('button', { name: '发送邮件' }).click();
  const reply = await delivered;
  assert.equal(reply.status(), 200, 'Email request: ' + (await reply.json()).code);
  await expect(verify.getByRole('status')).toContainText('验证链接');
  const verifyLink = await linkFor('verify');
  await page.goto(verifyLink);
  await page.getByRole('button', { name: '确认邮箱' }).click();
  await expect(page.getByText('邮箱已验证。')).toBeVisible();
  assert.equal((await post('/api/auth/email/confirm', { token: verifyLink.split('/').at(-1) })).status(), 400);
  const accepted = await post('/api/auth/recovery', { email });
  const unknown = await post('/api/auth/recovery', { email: 'unknown-' + email });
  assert.equal(accepted.status(), unknown.status());
  assert.deepEqual(await accepted.json(), await unknown.json());
  const resetLink = await linkFor('reset');
  await page.goto(resetLink);
  await page.getByRole('main').getByLabel('新密码').fill(newPassword);
  await page.getByRole('button', { name: '重置密码' }).click();
  await expect(page.getByRole('dialog').getByRole('button', { name: '登录', exact: true })).toBeVisible();
  assert.equal((await login(oldPassword)).status(), 401);
  assert.equal((await login(newPassword)).status(), 200);
  assert.equal((await request.get(base + '/api/auth/me', { headers: { Authorization: 'Bearer ' + existing.token } })).status(), 401);
  assert.equal((await post('/api/auth/recovery/complete', {
    token: resetLink.split('/').at(-1), newPassword,
  })).status(), 400);
  console.log('PASS actual SMTP verification, generic reset response, one-time reset and session revocation');
} finally {
  await browser.close();
}