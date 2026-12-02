# 知识库生产验收

2026-11-26，T100，负责人AI。当前镜像`knowledge-production-66abaf60d846`，单机50在途工程验收通过。

| 要求 | 结果与证据 |
| --- | --- |
| Markdown/PDF实际入库、来源、页码与版本 | 可复现构建索引哈希634457bbd60c202c29eb20b6da5175940cb3aa1f63380b8341d5c81022984749；wsl/knowledge-reproducible-build.json |
| 检索、拒答与真实证据 | 诊断220题136正例全部命中、84负例全部拒绝；wsl/knowledge-semantic-production-diagnostics.json |
| 多轮、session、权限、时效、撤回及交易回归 | WSL完整103项通过，29.78秒；wsl/knowledge-production-current-final.log |
| 普通/管理员真实模型 | 候选7条普通、5轮管理员PDF数字及季度切换通过；KNOWLEDGE-production-candidate-live/admin.json |
| 公网持续容量 | 50在途、638/638成功、P95 29338.25ms、最长30750.6ms、326.1秒；KNOWLEDGE-production-public-soak.json |
| 发布与版本配对 | 激活就绪通过；KNOWLEDGE-production-activation.json；清单迁移/回退隔离验证KNOWLEDGE-production-manifest-migration.json |
| 数据恢复 | 最新实际备份隔离恢复，哈希/停用名单/查询通过，未修改运行卷；KNOWLEDGE-production-actual-restore.json |
| 回退兼容 | 旧镜像读取升级后会话库，再返回新版保留981条历史；KNOWLEDGE-production-rollback.json。未中断生产流量做回退 |
| 运维与质量退化发现 | 每日备份、每日04:00真实模型4题抽检、失败/26小时过期巡检接现有通知状态机；KNOWLEDGE-production-quality-job.json及final-state.json |
| 实际运行一致性 | 7个应用文件、4个运维脚本与工作区哈希匹配，healthy；KNOWLEDGE-production-running-audit.json |
| 可维护文档与skill | docs/KNOWLEDGE.md、KNOWLEDGE-OPERATIONS.md、DECISIONS.md、项目mall-knowledge技能已同步 |

## 限制与保留记录

220题为AI编写来源题，部分用于调试，不是独立人工认证，也不保证未来问题100%召回。模型服务仍可能短暂失败，证据核验失败时安全拒答、记录有限错误类别并接受巡检；不返回猜测答案。

早期公网86次中1次核验不可用记录保留在knowledge-history，没有足够历史分类信息确定当时根因；新增诊断后候选687次及公网638次未复现。该历史异常继续观察，不能称根因修复。启动注册429已通过专用账号池复用处理，未修改生产限流。

销售资料仍为明确标记的内部演示数据，真实销售聚合与维护后台另见T099。扫描PDF OCR、任意文件上传、向量索引、自由生成摘要、跨主机HA未据此实现；当前实际采用FTS5候选召回与受控模型原文证据核验。备份在单机私有目录，暂不自动删除，需持续关注磁盘；不是异地容灾。

操作与复验命令见docs/KNOWLEDGE-OPERATIONS.md；脚本及报告均位于项目内。上述限制保留为运营风险，不将一次成功测试扩大为长期SLA。
