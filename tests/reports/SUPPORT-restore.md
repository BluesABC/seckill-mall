# 真实状态快照与隔离恢复

2026-11-20，T082，AI。本机WSL+support-lab容器真实SQLite卷，认证HTTP仅为受控替身，不发送业务变更。

命令：`build/wsl/support-venv/bin/python tests/support_restore_live.py`，退出0。
证据：tests/reports/wsl/support-restore-real.json。

将当前maintenance.py内容传入容器独立命名空间，从/data/support.sqlite在线备份至/tmp私有临时目录；没有改动线上库、镜像或账号。使用恢复副本构造Agent，验证integrity_check=ok、历史和列表可读、其他拥有者404、PENDING确认已取消及文件0600。结束删除本次临时副本，不删除业务卷。

最终测量：快照40.87毫秒，快照+恢复验证72.33毫秒。样本为当前小型客服库，不是生产RTO；未模拟整机丢失、远程备份、断电/磁盘损坏或备份后业务对账，不承诺RPO。当前维护工具仍需随下一次镜像部署，不能将临时加载等同镜像已更新。
