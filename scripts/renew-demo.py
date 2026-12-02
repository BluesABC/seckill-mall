# 职责：为已过期或从未开场的演示商品续开七天秒杀场次，只划拨剩余未分配库存，不重置旧账本。
# 运行口径与所需环境见 docs/TESTING.md；代码阅读导航见 docs/CODE-READING.md。
"""为已过期的演示商品新建七天场次；只分配剩余未分配库存，不重置旧账本。

选择规则：每个在售商品取未分配库存最多的SKU，且该SKU没有未过期的READY/ACTIVE活动。
因此重复执行是幂等的：已有在售场次的商品不会重复划拨，也不会刷新已有场次的时间。
价格优先沿用该SKU最近一次活动价，其次取SKU基准价。
"""
import json
import os
import time
import urllib.request

from data import connect

URL = os.environ.get('MALL_ORDER_URL', 'http://127.0.0.1:8082')
SESSION_MS = 7 * 86400000


def call(path, body, token=None):
    """调用真实管理接口；不打印密码或会话令牌，失败交由调用方排查。"""
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    request = urllib.request.Request(URL + path, data=json.dumps(body).encode(),
                                     headers=headers)
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def candidates(now):
    """只读挑选续场目标：每商品一个SKU，且没有未过期活动。"""
    with connect(os.environ.get('MALL_DB_NAME', 'seckill_mall')) as db:
        with db.cursor() as cursor:
            cursor.execute(
                """SELECT s.id, s.unallocated_stock, COALESCE(
                (SELECT ast.price_fen FROM activity_stock ast WHERE ast.sku_id=s.id
                 ORDER BY ast.activity_id DESC LIMIT 1), s.price_fen)
                FROM skus s JOIN goods g ON g.id=s.goods_id
                WHERE g.enabled=1 AND s.unallocated_stock>0
                AND s.id = (SELECT s2.id FROM skus s2 WHERE s2.goods_id=s.goods_id
                            AND s2.unallocated_stock>0
                            ORDER BY s2.unallocated_stock DESC, s2.id LIMIT 1)
                AND NOT EXISTS (SELECT 1 FROM activity_stock ast JOIN activities a
                  ON a.id=ast.activity_id WHERE ast.sku_id=s.id
                  AND a.status IN ('READY','ACTIVE') AND a.ends_at_ms>%s)
                ORDER BY s.goods_id""", (now,))
            return cursor.fetchall()


def main():
    now = int(time.time() * 1000)
    rows = candidates(now)
    if not rows:
        print('No expired goods need renewal; existing sessions preserved')
        return
    token = call('/api/auth/login', {'username': os.environ['MALL_ADMIN_USERNAME'],
                                     'password': os.environ['MALL_ADMIN_PASSWORD']})['token']
    created = skipped = 0
    for sku, remaining, price in rows:
        if remaining <= 0:
            skipped += 1
            continue
        activity = call('/api/admin/activities', {
            'name': 'DROP · 新场限时发售', 'skuId': str(sku),
            'stock': str(min(10, remaining)), 'priceFen': str(price),
            'startsAtMs': str(now - 60000), 'endsAtMs': str(now + SESSION_MS)}, token)
        # 若激活失败，保留READY记录供管理员重试activate，不自动重复划拨。
        call('/api/admin/activities/' + activity['activityId'] + '/activate',
             {'skuId': str(sku)}, token)
        created += 1
    print(f'Created {created} seven-day sessions; skipped {skipped} SKUs without '
          'unallocated stock')


if __name__ == '__main__':
    main()
