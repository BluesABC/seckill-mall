# 云端客服发布结果（2026-11-20）

用户明确授权“现在发布并验证”。014_support_cases已应用，新order/support/gateway健康。服务复用原数据库和业务卷，保留域名TLS及学习工作台路由。

首次发布失败：新support动态占用了gateway固定172.30.85.10，网关和自动回滚均遇地址冲突。已停新support并断开其测试阶段网络占用、恢复旧gateway；修正候选覆盖层，将support固定为核对空闲的172.30.85.20，再次发布成功。此处确有网关中断，不能声称零停机。最终发布操作32.5秒，不含前一失败恢复耗时。

发现云端挂载学习工作台的nginx主配置覆盖镜像。未修改/opt/learning-workbench/gateway.conf，在商城私有暂存生成cloud-combined.conf副本，保留study路由并补客服include，作为新gateway挂载。日后重新部署须继续使用候选paths覆盖层，否则会丢客服接入。

证据SUPPORT-cloud-release.json、SUPPORT-cloud-smoke.json。云端Linux经真实HTTPS域名验收：首页、订单/秒杀健康、商品目录、真实模型本人订单查询、历史/列表、匿名历史401、study首页200；专属测试账号，无订单/退款/库存写操作。查询3486.61毫秒。

本机WSL公网访问出现连接重置，外部web工具也不可访问，未以云端回环式公网检查冒充外部客户端验收。后续还需外部浏览器Cookie/CSRF、云端50等待者负载、告警与数据保留；整体验收矩阵保持未完成。旧镜像回滚覆盖已保留；014和support卷不删除。原备份已完整隔离恢复验证。
