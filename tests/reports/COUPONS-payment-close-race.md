# 优惠券并发支付/取消阶段验收

2026-12-03，T103，负责人AI。

结论：MOCK本地事务并发子阶段通过，真实支付渠道与完整生产门禁仍未完成。

命令（WSL Ubuntu，项目根目录）：

```bash
mvn -q -f src/order/pom.xml -Dmall.build.directory=/mnt/e/c++project/seckill-mall/build/wsl/order-coupons test-compile
python3 scripts/run-coupons-database-probe.py --checkout
```

编译、探针均退出0。实际Linux内核6.18.58.1-microsoft-standard-WSL2；使用现有隔离库coupon_test_dc928b9998e74dc7，未修改业务库结构或清空卷。

24轮独立订单通过CountDownLatch同时放行支付与取消，Future限制30秒等待且传播异常。支付胜10轮、关闭胜14轮。支付胜时必须PAID/USED/库存9；关闭胜时必须CLOSED/AVAILABLE/库存10。胜方重复执行后券事件恰为LOCK加USE或RELEASE共2条；支付胜后退款库存恢复10。所有检查通过，既有领取/取消复用/退款、隔离、秒杀事务等探针一起通过。

新增测试位于CouponCheckoutProbe；runner持久化paymentCloseRace，缺少该证据即失败，避免旧编译产物冒充通过。报告：wsl/coupons-checkout-probe.json及wsl/coupons-payment-race.log。

边界：并发调度是实际线程竞争，并非可穷举所有交错。覆盖Servlet控制器与真实MySQL/Redis，不经过公网HTTP、不调用真实支付渠道。真实微信支付意图、回调与渠道关单竞争，秒杀HTTP/MQ组合、容量故障及完整回退仍待后续验收。此次未改变产品接口或状态机。
