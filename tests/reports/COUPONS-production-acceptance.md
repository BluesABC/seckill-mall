# 优惠券生产验收报告

日期：2026-12-03（Asia/Shanghai）。结论：未通过完整生产验收，禁止将以下局部通过解释为生产容量、HA或发布门禁通过。

## 本轮实际执行

环境：WSL Ubuntu + Docker Desktop，本机 seckill-mall-stack；未访问云端。

| 检查 | 命令（项目根目录，WSL） | 退出码与结果 |
| --- | --- | --- |
| MySQL只读对账 | `python3 scripts/audit-coupons.py --database seckill_mall --container seckill-mall-stack-mysql-1` | 0；11项违规数均0 |
| 单活动逐预占跨存储核对 | `python3 scripts/audit-coupon-cross-store.py --database seckill_mall --prefix seckill --campaign 3 --mysql-container seckill-mall-stack-mysql-1 --redis-container seckill-mall-stack-redis-1` | 0；8条成功记录一致，余量92/初始100，processing=0、pending=0、unmirrored=0 |
| 真实网关本人券与会话历史 | `build/wsl/support-venv/bin/python scripts/check-coupon-support-gateway.py` | 0；聊天及历史200，私有券响应标记存在 |

上述报告分别为 wsl/coupons-audit.json、wsl/coupons-cross-store.json、wsl/coupons-support-gateway.json。系统python3执行客服检查因缺httpx失败，未作为通过证据；使用现有项目虚拟环境重跑成功。网关测试创建独立测试账号并注销，未清空业务数据。耗时未记录。

## 尚未通过的门禁

- 支付成功与关闭并发、同券并发争用及事务失败的完整实测证据。
- 显式允许秒杀用券的HTTP/MQ全链路，以及券失败不按原价建单的组合验证。
- 限量抢券整链路容量目标、到账P95/P99、持续负载、积压和故障恢复窗口。
- Redis业务节点采用候选镜像后的真正冷启动及故障转移；隔离RDB恢复不能替代。
- 完整服务回退、生产监控与云端环境验收；真实资金渠道未验证。

已有证据与其范围详见 COUPONS-acceptance.md。T103保持进行中，后续应继续实现和实测，不以生成报告关闭任务。
