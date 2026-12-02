# 50人等待：真实模型突发验收

2026-11-20，T087，AI；WSL2/Docker Desktop单实例support-lab，4执行槽、总在途50、60秒排队超时、执行45秒协作预算。客服Nginx单IP突发60、读取等待120秒，其他接口不改；每用户20次/分钟保留。

入口：SUPPORT_BURST_COUNT=50 build/wsl/support-venv/bin/python tests/support_burst_live.py，退出0。5个隔离测试账号各10个独立会话，真实DeepSeek查询本人订单；50同时发起，避免会话锁分片碰撞。测试为只读，未重置业务数据。

结果：50/50 HTTP200且无业务error，0拒绝；之后恢复请求成功。端到端最小3620.92ms、中位24476.91ms、nearest-rank P95 44771.77ms、最大46828.39ms。证据wsl/support-fifty-real.json和support-fifty-real.log。镜像重建/健康与nginx -t通过，support-queue-deploy.log。

这证明单轮50等待者可被接住，不是50个并行模型执行，也不是持续吞吐/SLA、写操作容量或生产资源证明。等待时间较长；尚需确定可接受P95及持续到达率，并验证长时负载/取消/重启。快拒绝的吞吐不得计作有效服务容量。耗时为逐请求实测，其他未记录。
