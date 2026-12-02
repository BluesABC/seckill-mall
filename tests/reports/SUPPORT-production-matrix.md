# 客服生产验收矩阵（当前）

更新：2026-11-21。当前约定的生产落地基线验收完成，进度以docs/PROGRESS.md为准。

| 要求 | 权威证据 | 结论 |
| --- | --- | --- |
| 方案写成项目skill并实施 | .agents/skills/support-production/SKILL.md；云端release/patch报告 | 已实施，关键限制已记录 |
| 用户/session隔离、历史和分页 | support-session-real.log、support-history-pages-real.log | 真实网关/Java/SQLite/浏览器通过 |
| Function calling、计划、反思 | support-reasoning-live.json、云端smoke | 真实模型协议通过，写操作仍需程序校验和确认 |
| 普通加购/售后/人工闭环 | support-business-documented-admin.log、support-handoff-unit.log | 功能通过；申请不代表资金到账 |
| 云端TLS/Cookie/刷新恢复 | support-cloud-cookie/result.json；用户确认两站可访问 | 经SSH代理保持TLS校验的浏览器通过；直连测试路径reset已另记 |
| 请求预算、取消、优雅退出 | SUPPORT-lifecycle.md、support-cancellation-unit.log | 通过；协作截止非硬实时保证 |
| 50在途容量 | SUPPORT-cloud-fifty.json | 单次50/50及5分钟419/419成功，P95约41.9秒，SUPPORT-cloud-soak.md |
| 状态文件权限与恢复 | support-permissions-deploy.log、SUPPORT-cloud-backup-restore.json | 0700/0600、完整MySQL隔离恢复通过 |
| 自动客服快照与正文保留 | SUPPORT-cloud-auto-backup-restore.json、SUPPORT-cloud-retention.json | 每日备份/正文30天小时清理已部署；用户选择备份暂不删，单机本地存储 |
| 指标/业务失败/巡检 | SUPPORT-cloud-business-metrics-smoke.json、SUPPORT-cloud-probe.json | 已部署，含HTTP200业务失败、磁盘/备份/清理状态；日志查询串隐私线上验证通过 |
| 企业微信告警/恢复送达 | support-notification-integration-unit.log、SUPPORT-cloud-notification-config.json | SUPPORT-wecom-live.json：真实API接受演练告警与恢复、重复抑制通过；正式巡检正常 |
| 发布与回滚准备 | SUPPORT-cloud-release.md、SUPPORT-cloud-rollback-check.json | 已上线；首次地址冲突曾中断，已修复，保留原镜像/数据，不宣称零停机 |

当前工程基线：单机4执行槽、总在途50、排队60秒、执行45秒协作预算、网关120秒。容量P95目标暂定60秒，须以持续实验结果验证，不是对外SLA。异地备份、跨主机HA、支付渠道真实资金均不在本次已验证范围。
