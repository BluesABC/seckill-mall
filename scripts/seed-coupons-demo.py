# 职责：通过真实管理接口建立演示优惠券模板/活动（公开领取、限时抢券、定向发放），可重复执行。
# 运行口径与所需环境见 docs/TESTING.md；代码阅读导航见 docs/CODE-READING.md。
"""演示优惠券发放：公开领取、限时抢券、管理员定向发放给全部启用账号。

所有写入都经真实管理接口（不直接改库、不绕过活动额度）；重复执行时按标题复用已建模板与
活动、按稳定批次ID复用定向发放，因此不会重复发券或刷新已有活动时间。限时抢券的领取入口在
C++（/api/seckill/coupons/claim），本脚本只负责按Saga发布账本，不代领。
"""
import json
import os
import time
import urllib.request
import uuid

from data import connect

URL = os.environ.get('MALL_ORDER_URL', 'http://127.0.0.1:8082')
DAY_MS = 86400000
# 固定命名空间：同活动同一批用户重复执行得到同一批次ID，从而幂等。
BATCH_NAMESPACE = uuid.UUID('6f1d3c2a-9b4e-5d7c-8a10-2b3c4d5e6f70')


def call(path, body, token=None, method='POST'):
    """调用真实接口；只发送JSON，不打印密码或会话令牌。"""
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(URL + path, data=data, headers=headers, method=method)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def existing_templates(token):
    items = call('/api/admin/coupon-templates?limit=100', None, token, 'GET')['items']
    return {row['title']: row for row in items}


def existing_campaigns(token):
    return call('/api/admin/coupon-campaigns?limit=100', None, token, 'GET')['items']


def template(token, known, title, kind, threshold, face, now, allow_seckill=False):
    """按标题复用模板；模板规则发布后不可原地修改，因此不同规则必须用不同标题。"""
    if title in known:
        return int(known[title]['id'])
    created = call('/api/admin/coupon-templates', {
        'title': title, 'kind': kind, 'thresholdFen': str(threshold), 'faceFen': str(face),
        'scopeKind': 'ALL', 'scopeTargets': [], 'allowSeckill': allow_seckill,
        'validFromMs': str(now - 60000), 'validUntilMs': str(now + 30 * DAY_MS)}, token)
    return int(created['templateId'])


def campaign(token, known, rule_id, mode, total, window_ms, now):
    """同一模板+模式复用未过期的活动，避免重复占用但保留活动额度。"""
    for row in known:
        if (int(row['template_id']) == rule_id and row['mode'] == mode
                and row['state'] in ('DRAFT', 'ACTIVE')
                and int(row['claim_until_ms']) > now):
            return int(row['id']), row['state']
    created = call('/api/admin/coupon-campaigns', {
        'templateId': str(rule_id), 'mode': mode, 'totalCount': str(total),
        'claimFromMs': str(now - 60000), 'claimUntilMs': str(now + window_ms)}, token)
    return int(created['campaignId']), 'DRAFT'


def activate(token, campaign_id, mode):
    if mode == 'FLASH':
        # 抢券发布Saga：DB版本→PREPARING账本→活动发布→Redis激活，重复调用按原epoch重放。
        return call('/api/admin/coupon-campaigns/%d/flash/publish' % campaign_id, {}, token)
    return call('/api/admin/coupon-campaigns/%d/state' % campaign_id,
                {'state': 'ACTIVE'}, token)


def enabled_users():
    """只读查询发放对象；写操作仍全部由管理接口完成。"""
    with connect(os.environ.get('MALL_DB_NAME', 'seckill_mall')) as db:
        with db.cursor() as cursor:
            cursor.execute('SELECT id FROM users WHERE enabled=1 ORDER BY id')
            return [row[0] for row in cursor.fetchall()]


def issue(token, campaign_id, reason, users):
    """按100人上限分批定向发放；批次ID由活动与名单决定，重跑不会重复发券。"""
    done = failed = 0
    for start in range(0, len(users), 100):
        chunk = users[start:start + 100]
        batch = str(uuid.uuid5(BATCH_NAMESPACE, '%d:%s' % (campaign_id, ','.join(map(str, chunk)))))
        result = call('/api/admin/coupon-issue-batches', {
            'batchId': batch, 'campaignId': str(campaign_id), 'reason': reason,
            'userIds': [str(user) for user in chunk]}, token)
        for item in result['items']:
            if item['state'] == 'SUCCEEDED':
                done += 1
            else:
                failed += 1
    return done, failed


def main():
    now = int(time.time() * 1000)
    token = call('/api/auth/login', {'username': os.environ['MALL_ADMIN_USERNAME'],
                                     'password': os.environ['MALL_ADMIN_PASSWORD']})['token']
    known = existing_templates(token)
    # 面额与门槛均为整数分；秒杀默认不可用券（allowSeckill=False）。
    newbie = template(token, known, '新客无门槛 20 元券', 'AMOUNT', 0, 2000, now)
    threshold300 = template(token, known, '满 300 减 50', 'THRESHOLD', 30000, 5000, now)
    flash500 = template(token, known, '限时抢券 满 500 减 80', 'THRESHOLD', 50000, 8000, now)
    campaigns = existing_campaigns(token)
    plan = [('PUBLIC', newbie, 500, 14 * DAY_MS),
            ('PUBLIC', threshold300, 300, 14 * DAY_MS),
            ('FLASH', flash500, 100, 7 * DAY_MS),
            ('DIRECT', threshold300, 300, 14 * DAY_MS)]
    state_note = []
    direct = None
    for mode, rule, total, window in plan:
        campaign_id, state = campaign(token, campaigns, rule, mode, total, window, now)
        if state != 'ACTIVE':
            activate(token, campaign_id, mode)
        state_note.append('%s/%d' % (mode, campaign_id))
        if mode == 'DIRECT':
            direct = campaign_id
    users = enabled_users()
    done, failed = issue(token, direct, '老客回馈：定向发放满减券', users)
    print('templates=%d,%d,%d campaigns=%s directIssued=%d failed=%d targets=%d' % (
        newbie, threshold300, flash500, ','.join(state_note), done, failed, len(users)))


if __name__ == '__main__':
    main()
