# 优惠券验收清单（T103，持续更新）

日期：2026-12-02。状态：进行中，不能据此宣布生产可用。实现目标见项目mall-coupons技能；PROGRESS为阶段进度真相源。

| 目标 | 当前证据 | 缺口 |
| --- | --- | --- |
| 普通领取、定向批次、防重复与额度 | wsl/coupons-checkout-probe.json、coupons-database-probe.json | 完整HTTP与故障覆盖 |
| 真实身份隔离、读取他人结果拒绝、管理员权限 | wsl/coupons-checkout-probe.json：realSessionIsolation | 非公网HTTP，需Python客服到Java联调 |
| 普通结算、试算、锁券、取消复用、退款不返券 | wsl/coupons-checkout-probe.json | 真实渠道及支付/关闭并发竞争覆盖 |
| 全量实际优惠排名 | wsl/coupons-checkout-probe.json：globalRecommendation，52券跨页负向面额比较 | 更大数据量性能 |
| C++ relay、真实RocketMQ、Java事务、ACK丢失重投 | wsl/coupons-mq.json | C++ HTTP入口及更多崩溃恢复场景 |
| 秒杀活动价用券、失败补偿、退款实付 | wsl/coupons-checkout-probe.json：seckillTransactions | 完整HTTP/MQ组合验证 |
| 用户与管理员页面 | wsl/coupons-ui/result.json、coupons-admin-ui/result.json | 浏览器API为fixture，需真实联调 |
| 客服本人券只读工具、计划、答复及历史隐私 | wsl/coupons-support-chat.log、coupons-support-privacy.log | 实际Java及客服展示联调；不可用原因查询能力尚需核查 |
| SQL对账及负例 | wsl/coupons-audit.json、coupons-audit-detection.json | 已确认schema夹具缺券1条，整体报告仍false；不可忽略新异常 |
| Redis内部及逐预占跨存储核对 | wsl/coupons-cross-store.json | 单个已收敛活动，尚需更多负例和运行中收敛观察 |
| 容量与故障指标 | 尚无完整报告 | 领取容量目标、P95/P99、实际到账、积压、重启及恢复窗口待实测 |
| 发布、回滚和运营监控 | 尚未完成本功能发布验收 | 不以旧客服发布授权或旧镜像报告代替本次门禁 |

报告路径以本目录为基准。窄范围检查不支持更广的通过声明；运行版本、源码变化及报告时效还需最终审计。真实支付资金、生产迁移和上线另按授权范围执行。
