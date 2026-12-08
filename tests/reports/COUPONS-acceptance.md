# 优惠券验收清单（T103，持续更新）

日期：2026-12-03。状态：进行中，不能据此宣布生产可用。实现目标见项目mall-coupons技能；PROGRESS为阶段进度真相源。

| 目标 | 当前证据 | 缺口 |
| --- | --- | --- |
| 普通领取、定向批次、防重复与额度 | wsl/coupons-checkout-probe.json、coupons-database-probe.json；T106-coupons-demo.md真实HTTP领取/定向演示 | 更多故障覆盖与容量 |
| 真实身份隔离、读取他人结果拒绝、管理员权限 | wsl/coupons-checkout-probe.json：realSessionIsolation | 非公网HTTP，需Python客服到Java联调 |
| 普通结算、试算、锁券、取消复用、退款不返券 | wsl/coupons-checkout-probe.json | 真实渠道及支付/关闭并发竞争覆盖 |
| 全量实际优惠排名 | wsl/coupons-checkout-probe.json：globalRecommendation，52券跨页负向面额比较 | 更大数据量性能 |
| C++ relay、真实RocketMQ、Java事务、ACK丢失重投 | wsl/coupons-mq.json；T106-coupons-demo.md真实HTTP抢券到账 | 更多崩溃恢复场景与容量 |
| 秒杀活动价用券、失败补偿、退款实付 | wsl/coupons-checkout-probe.json：seckillTransactions | 完整HTTP/MQ组合验证 |
| 用户与管理员页面 | wsl/coupons-ui/result.json、coupons-admin-ui/result.json；T106-coupons-demo.md真实用户旅程8/8 | 管理员页面更完整真实联调，不能将用户旅程等同全部页面验收 |
| 客服本人券只读工具、计划、答复及历史隐私 | wsl/coupons-support-chat.log、coupons-support-privacy.log | T107-support-upgrade.md已验证本机真实券工具；新增历史隐私修复40项回归通过，候选已本机切换；coupons-support-gateway.json验证网关本人空券页与历史，coupons-support-startup.json验证隔离候选非空钱包；完整回退及容量仍待完成 |
| SQL对账及负例 | wsl/coupons-audit.json、coupons-audit-detection.json | 旧隔离库存在故意缺券夹具；T106本机业务库11项CLEAN，需区分数据库/报告时间，不能忽略新异常 |
| Redis内部及逐预占跨存储核对 | wsl/coupons-cross-store.json | 单个已收敛活动，尚需更多负例和运行中收敛观察 |
| 容量与故障指标 | 尚无完整报告 | 领取容量目标、P95/P99、实际到账、积压、重启及恢复窗口待实测 |
| 发布、回滚和运营监控 | 尚未完成本功能发布验收 | 不以旧客服发布授权或旧镜像报告代替本次门禁 |

报告路径以本目录为基准。窄范围检查不支持更广的通过声明；运行版本、源码变化及报告时效还需最终审计。真实支付资金、生产迁移和上线另按授权范围执行。

Redis恢复补证：wsl/coupons-redis-backup-restore.json通过，隔离加载47键且源哈希不变；不代表业务节点已更新或完整故障转移通过。

并发子阶段新增证据：COUPONS-payment-close-race.md，24轮真实数据库MOCK支付/取消竞争通过（10支付/14关闭），含重复操作券事件与库存校验；真实渠道关单仍未覆盖。

秒杀正向HTTP补证：wsl/coupons-seckill-http.json通过真实选券前置/C++验证码与抢购/MQ异步建单/MOCK支付重放/USED，优惠100分、实付99800分；失败补偿全链路及容量尚未覆盖。管理员登录401已按部署文档定位为首次引导密码与当前密码不同，不是登录功能故障。
