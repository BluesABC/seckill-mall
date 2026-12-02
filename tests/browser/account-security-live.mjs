import assert from 'node:assert/strict';
import { chromium, expect } from '../../build/wsl/browser/node_modules/@playwright/test/index.mjs';

const base = process.env.SHOP_BASE_URL || 'http://127.0.0.1:18080';
const username = 'security_' + Date.now();
const oldPassword = 'Account-test-only-2026';
const newPassword = 'Account-test-replaced-2026';
const browser = await chromium.launch({ headless: true, args: ['--no-sandbox'] });
try {
  const page = await browser.newPage();
  const request = page.request;
  const post = (path, data, token) => request.post(base + path, {
    data, headers: token ? { Authorization: 'Bearer ' + token } : {},
  });
  const login = password => post('/api/auth/login', { username, password });
  assert.equal((await post('/api/auth/register', { username, password: oldPassword })).status(), 201);
  const second = await (await login(oldPassword)).json();
  const activities = await (await request.get(base + '/api/activities')).json();
  const active = activities.items.find(item => item.status === 'ACTIVE');
  assert.ok(active, 'Requires a seeded active campaign');
  const captcha = '/api/seckill/captcha?activityId=' + active.activityId + '&skuId=' + active.skuId;
  const get = (path, token) => request.get(base + path, { headers: { Authorization: 'Bearer ' + token } });
  assert.equal((await get(captcha, second.token)).status(), 200);
  async function browserLogin(password) {
    await page.getByRole('button', { name: '登录 / 注册' }).click();
    const dialog = page.getByRole('dialog');
    await dialog.getByLabel('用户名', { exact: true }).fill(username);
    await dialog.getByLabel('密码', { exact: true }).fill(password);
    await dialog.getByRole('button', { name: '登录', exact: true }).click();
    await expect(dialog).toBeHidden();
    return page.evaluate(() => JSON.parse(sessionStorage.getItem('shijian.session')).token);
  }
  await page.goto(base);
  const first = await browserLogin(oldPassword);
  await page.getByRole('button', { name: '个人信息' }).click();
  await page.getByRole('button', { name: '修改密码' }).click();
  const form = page.getByRole('dialog', { name: '修改密码' });
  await form.getByLabel('当前密码').fill('wrong-password');
  await form.getByLabel('新密码').fill(newPassword);
  await form.getByRole('button', { name: '保存新密码' }).click();
  await expect(form.getByRole('alert')).toContainText('当前密码不正确');
  assert.equal((await get('/api/auth/me', second.token)).status(), 200);
  await form.getByLabel('当前密码').fill(oldPassword);
  await form.getByRole('button', { name: '保存新密码' }).click();
  await expect(form).toBeHidden();
  await expect(page.getByRole('button', { name: '登录 / 注册' })).toBeVisible();
  for (const token of [first, second.token]) {
    assert.equal((await get('/api/auth/me', token)).status(), 401);
    assert.equal((await get(captcha, token)).status(), 401);
  }
  assert.equal((await login(oldPassword)).status(), 401);
  const third = await browserLogin(newPassword);
  const fourth = await (await login(newPassword)).json();
  await page.getByRole('button', { name: '个人信息' }).click();
  await page.getByRole('button', { name: '退出所有设备' }).click();
  await expect(page.getByRole('button', { name: '登录 / 注册' })).toBeVisible();
  for (const token of [third, fourth.token]) {
    assert.equal((await get('/api/auth/me', token)).status(), 401);
    assert.equal((await get(captcha, token)).status(), 401);
  }
  console.log('PASS password change and logout-all revoke both Java and C++ sessions');
} finally {
  await browser.close();
}
