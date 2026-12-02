# 知识库生产验收矩阵

2026-11-26，T100，负责人AI。状态：进行中。线上镜像`knowledge-production-66abaf60d846`。诊断版本持续候选687次全部通过；原公网86次中1次核验不可用安全拒答的缺陷仍未关闭，新版公网持续测试运行中。

| 验收范围 | 当前证据 | 判断 |
| --- | --- | --- |
| 来源、PDF页码、真实提取 | knowledge-reproducible-build.json、KNOWLEDGE-pdf.md | 已验证文字PDF，未含OCR |
| 召回与无答案 | knowledge-semantic-production-history-policy.json，136正例全部命中、84负例误接受1 | 当前来源题通过工程门槛，不是独立人工认证 |
| 多轮/session/权限与撤回 | knowledge-production-followup-full.log，99项 | 已验证本地回归 |
| 管理员PDF数字与连续追问 | KNOWLEDGE-production-candidate-admin.json，5轮 | 已验证真实模型与Java管理员身份 |
| 50在途持续容量 | KNOWLEDGE-production-candidate-soak.json，691/691，P95约24.5秒 | 候选服务接口通过，未覆盖公网持续负载 |
| 正式发布/就绪 | KNOWLEDGE-production-activation.json | 已上线，持久索引校验通过 |
| 公网真实问答 | KNOWLEDGE-production-public-live.json，3条 | 已通过TLS、公网入口、来源与越权拒绝 |
| 备份及恢复 | KNOWLEDGE-production-actual-restore.json | 实际线上知识快照隔离恢复，哈希/停用状态/查询通过 |
| 旧版数据兼容及返回新版 | KNOWLEDGE-production-rollback.json | 隔离卷981条历史保留；未做生产流量切换演练 |
| 定时备份及巡检 | KNOWLEDGE-production-operations.json | 两任务success、timer active |
| 知识质量持续退化发现 | KNOWLEDGE-production-quality-job.json、knowledge-quality-monitor-unit.log | 每日4题真实模型任务与失败/26小时过期巡检已部署，首次OK；非全面质量保证 |
| 最终文档及运行版本审计 | KNOWLEDGE-production-running-audit.json、KNOWLEDGE-OPERATIONS.md | 7个应用文件及4个运维文件匹配；公网质量缺陷仍待关闭 |

诊断补丁增加timeout/invalid_evidence/provider_error/unexpected低基数指标，不记录异常正文。评测清单与镜像配对迁移及回退已在隔离卷验证，见KNOWLEDGE-production-manifest-migration.json。每日哨兵不替代完整评测；当前诊断220题136正例全命中、84负例全拒绝，仍为AI编写来源题，不代表独立人工认证。

表中以knowledge-开头的JSON/log位于本目录wsl/，其余位于本目录。日常查询不保证100%召回；销售资料仍是演示，不代表实际业绩。未验证的范围不能由旧客服阶段的生产结论覆盖。

最终更新（2026-11-26）：公网638/638持续请求及103项完整回归通过；新版实际备份恢复、质量抽检/备份/巡检及运行哈希最终核对完成。T100验收结果以KNOWLEDGE-production-acceptance.md为准，本表较早进行中条目保留为审计历史。
