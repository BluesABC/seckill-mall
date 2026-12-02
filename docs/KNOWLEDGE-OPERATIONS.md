# 知识库运行与恢复

2026-11-26，T100。当前部署及状态以PROGRESS为准；证据见tests/reports/KNOWLEDGE-production-matrix.md。

## 构建与发布

先修改knowledge/public或最终销售PDF，升级文档版本，保持销售资料的internal/demo标记。WSL使用scripts/build-runtime-knowledge.py构建候选；离线与真实模型评测使用同一候选文件。prepare-knowledge-release.py校验索引、检索实现和实际模型配置匹配；不得在评测后重新构建另一个SQLite文件再发布。

知识索引运行在/data/knowledge/current.sqlite，指向releases中的不可变版本。正常发布使用knowledge_lifecycle.py publish，必须提供--index、--evaluation、--root。同版本正文不同会拒绝；没有通过门禁不得强行改名清单。当前模型变更也需要重新验收。客服镜像更新不会自动覆盖已存在的持久索引，新知识版本需明确发布；启动校验不匹配时应修正版本配对，不绕过门禁。

## 撤回与恢复

紧急撤回使用容器内knowledge_lifecycle.py revoke --root /data/knowledge --document 文档ID --reason 原因。后续检索与历史回答都会检查停用名单。取消撤回使用unrevoke并提供当前索引的评测清单。不要直接编辑索引正文。

每天02:30上海时间备份聊天库与知识索引，位于/var/lib/seckill-mall-support-backups；文件0600、目录0700，按用户决定暂不自动删除。知识索引必须与同名manifest一起保留，manifest包含质量门禁及backup_revocations。旧快照缺少停用状态时禁止自动假定所有文档有效。

恢复使用scripts/restore-knowledge-backup.py，目标必须为全新目录。先核对哈希和质量门禁，再写停用状态，再发布索引；恢复后验证公开问题、内部权限和停用文档。先在隔离卷演练，不能覆盖线上业务卷。现有实际快照恢复证据见KNOWLEDGE-production-actual-restore.json。

## 服务回退

本次部署原镜像及配置保存在KNOWLEDGE-production-activation.json引用的私有归档中。回退时恢复该归档中的images.json和paths.json到原Compose覆盖文件，只重建support，保留订单、网关及数据卷。必须同时核对运维脚本版本：旧镜像缺少新版知识模块，新版知识备份/质量任务不能继续按新版方式执行；相应旧脚本在KNOWLEDGE-production-operations.json及quality-job.json归档路径中。暂停相关定时器，恢复匹配脚本与配置，检查就绪后再启用合适任务。不得删除新建表、历史记录或知识版本来适配旧镜像。

隔离验证证明旧镜像能读取升级后的会话库，再返回新版保留981条历史；不是生产流量切换演练。回退后先验证就绪、本人历史、公开问答及内部隔离，再恢复业务流量。

## 监控与质量

每30秒巡检就绪、错误计数、存储和任务状态；使用既有企业微信私有配置发送异常与恢复。每日04:00上海时间真实模型抽检4题，失败或26小时未成功由巡检报警。检查systemctl status seckill-mall-support-knowledge-quality.service及timer，日志仅存计数/健康结果，不含密钥或用户正文。

每日哨兵不是全面召回测试。资料、模型、路由或检索代码改变后仍需完整发布评测；不断补充真实用户匿名问法及独立标注问题。当前220题包含用于调试的AI编写题，不能称独立人工质量认证。销售数据仍为示例，扫描件OCR和真实销售聚合不在当前已验证能力内。
