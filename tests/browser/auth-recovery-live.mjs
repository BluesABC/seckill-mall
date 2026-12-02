/** WSL 浏览器验收：使用真实认证服务撤销会话，确认重新登录后仍能访问购物车。 */
import assert from 'node:assert/strict';
import { chromium, expect } from '../../build/wsl/browser/node_modules/@playwright/test/index.mjs';

const base = process.env.SHOP_BASE_URL || 'http://127.0.0.1:18080';
const username = 'auth_test_' + Date.now();
const password = 'Auth-test-only-2026';
const browser = await chromium.launch({ headless: true, args: ['--no-sandbox'] });
try {
  const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto(base + '/#/shop/cart');
  await page.getByRole('main').getByRole('button', { name: '登录 / 注册' }).click();
  const dialog = page.getByRole('dialog');
  const user = dialog.getByRole('textbox', { name: '用户名' });
  const secret = dialog.locator('input[autocomplete$="-password"]');
  await expect(user).toBeFocused();
  await dialog.getByRole('button', { name: /创建账号/ }).click();
  await user.fill(username);
  await secret.fill(password);
  await dialog.getByRole('button', { name: '显示密码' }).click();
  await expect(secret).toHaveAttribute('type', 'text');
  await dialog.getByRole('button', { name: '创建并登录' }).click();
  await expect(dialog).toBeHidden();
  await expect(page).toHaveURL(/#\/shop\/cart$/);

  const token = await page.evaluate(() => JSON.parse(sessionStorage.getItem('shijian.session')).token);
  const headers = { Authorization: 'Bearer ' + token };
  assert.equal((await page.request.get(base + '/api/admin/users', { headers })).status(), 403);
  const goods = await (await page.request.get(base + '/api/goods')).json();
  const sku = goods.items.find(item => Number(item.unallocatedStock) > 0);
  assert.ok(sku, 'Test requires a stocked ordinary SKU');
  const add = await page.request.put(base + '/api/shop/cart', {
    headers,
    data: { skuId: sku.skuId, quantity: '1' },
  });
  assert.ok(add.ok(), 'Cart fixture should be saved');
  assert.ok((await page.request.post(base + '/api/auth/logout', { headers })).ok());
  assert.equal((await page.request.get(base + '/api/shop/cart', { headers })).status(), 401);
  await page.reload();
  await expect(dialog.getByRole('alert')).toContainText('登录已过期');
  await expect(user).toBeFocused();
  await user.fill(username);
  await secret.fill('wrong');
  await dialog.getByRole('button', { name: '登录', exact: true }).click();
  await expect(dialog.getByRole('alert')).toContainText('请检查用户名和密码');
  await secret.fill(password);
  await dialog.getByRole('button', { name: '登录', exact: true }).click();
  await expect(dialog).toBeHidden();
  await expect(page).toHaveURL(/#\/shop\/cart$/);
  await expect(page.getByRole('main').getByText(sku.title, { exact: true })).toBeVisible();
  assert.deepEqual(errors, []);
  console.log('PASS mobile registration, password visibility, admin 403, revocation, login retry and saved cart');
} finally {
  await browser.close();
}
