# 优惠券云端后端与迁移发布

2026-12-04（Asia/Shanghai），负责人AI。

结论：云端匹配后端与015–019迁移已完成并通过真实业务检查。此前页面发布报告中的“云端券表缺失”限制已被本次发布解决。

发布前云端迁移仅001–014。上传本机已验证amd64订单/C++/工具镜像，SHA256核对后加载；mysqldump --single-transaction保存私有gzip备份，保留旧服务镜像ID、images-before.json与rollback.json。迁移工具按既有校验和增量执行，再仅重建order/seckill/relay，Compose --wait成功。MySQL、Redis、客服、网关与study未在此步骤重建。版本、备份路径及回退配置见COUPONS-cloud-backend-release.json；备份未进行完整恢复演练。

通过服务器真实网关验证：管理员认证、创建PUBLIC/FLASH测试活动，公开领取重复请求返回相同券ID，C++抢券经真实RocketMQ消费到账，钱包券ID匹配。进一步验证普通结算抵扣100分，重复MOCK支付、退款后券保持USED。测试账号与交易记录保留；活动3/4为最后一轮验收活动，活动1/2来自首次领券冒烟，不清空额度或幂等记录。管理员初始环境密码与当前密码不一致，使用既有演示配置成功登录，未重置账户。HTTP证据见COUPONS-cloud-http.json。

11项只读SQL对账全为0，见COUPONS-cloud-audit.json。服务器通过TLS域名解析到127.0.0.1验证mall网关与订单健康，study返回200；该检查不等同外部网络可达或容量测试。

限制：支付为MOCK，无真实资金；未证明云端高并发容量、HA、故障恢复时限或完整回退。新增表与数据在镜像回退时保留，不能用旧备份覆盖发布后的新交易。T103保持进行中。
