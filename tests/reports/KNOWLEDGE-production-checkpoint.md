# 知识库生产候选验收检查点

日期：2026-11-26，负责人AI，任务T100，状态进行中。候选镜像：`seckill-mall-support:knowledge-production-4a6a05ee11df`。尚未激活线上。

## 已验证

- WSL完整回归99项通过，34.57秒，见`wsl/knowledge-production-followup-full.log`。
- 220题真实模型评测：136个正例正确证据全部命中，84个负例误接受1个，核验错误0。题目为AI编写且部分用于调试，不是独立人工认证。见`wsl/knowledge-semantic-production-history-policy.json`。
- 云端候选7条真实模型/Java普通身份对话通过，含同会话连续追问；业务接口仅允许GET。见`KNOWLEDGE-production-candidate-live.json`。
- 云端候选真实HTTP服务按4执行槽、50在途配置持续运行：50并发，691次请求，失败0，P95 24481.77毫秒，最长25682.73毫秒，总测量324.73秒（包括最后一轮排空）。每条检查来源存在及预期规则正文。见`KNOWLEDGE-production-candidate-soak.json`。
- 候选首次初始化、重启索引保留、独立聊天库与知识索引备份恢复通过，恢复后查询验证通过，未触及业务卷。见`KNOWLEDGE-production-rehearsal.json`。

## 尚待完成

1. 管理员身份下实际PDF数字及连续销售追问的候选真实模型验收。
2. 新版本发布与回退路径演练、线上备份任务升级及实际恢复核对。
3. 公网网关路径的发布后验证、持续监控和质量退化告警闭环。
4. 同步知识维护说明与最终生产验收矩阵，核对所有门禁后才能宣告完成。

负载测试共享现有客服网络身份，使用隔离状态卷与真实模型、Java普通用户身份；未覆盖公网Nginx/TLS入口。它证明候选服务在上述固定环境与问题集下通过容量目标，不证明任意问题100%召回或长期SLA。销售资料目前仍为明确标记的示例，不代表实际业绩。

2026-11-26补充：上述管理员PDF候选多轮门禁已通过，5轮实际Java ADMIN身份/真实模型问答全部成功，证据KNOWLEDGE-production-candidate-admin.json。发布回退、线上备份与告警及最终矩阵仍未完成。
