# 云端备份完整恢复演练

2026-11-20，T091。云端备份通过SSH加密读入内存，在WSL Linux隔离MySQL容器恢复；无网络、无端口映射、384MiB内存限制、独立匿名数据卷。Windows只负责SSH/WSL调度，不用Windows数据库替代Linux验证。

命令：python scripts/test-cloud-backup-restore.py，最终退出0。证据SUPPORT-cloud-backup-restore.json。

恢复完成后核对13条历史迁移记录，随后在隔离副本执行014_support_cases.sql并确认工单表存在。耗时23.94秒（含初始化）；不是生产RTO承诺。结束停止并自动删除本次临时容器及匿名卷，未覆盖云端库、未修改其他测试库，备份正文未写入报告或日志。

首轮误将MySQL初始化临时server ping视作就绪，恢复失败；已增加完整初始化标记检查后通过。尚未演练云端整机丢失、备份加密异地保管或备份后交易增量恢复。
