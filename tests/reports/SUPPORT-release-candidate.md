# 客服候选发布包（尚未上线）

2026-11-20。包目录build/wsl/support-release-20261120，images.tar 321525760字节。固定order/gateway/support/migrate镜像ID和标签、文件SHA256见SUPPORT-release-manifest.json。包不含env、密钥或业务数据库。

云端只读迁移记录：001–013已应用且SHA256全部匹配，仅缺014_support_cases；见SUPPORT-cloud-migrations.json。工具镜像内014与本地文件SHA256一致（89ac5b8302737e325458286f884253d6b15dcf4caa4e6c2006b0511f607cea6d）。未执行云端迁移。

发布前：验证包哈希；保留当前order/gateway镜像（ID已预检记录）并备份原配置和MySQL；配置生产模型密钥（不写入包）；将包中support配置与现有compose/domain覆盖组合验证，禁止替换现有TLS层；确保数据卷名与原业务身份一致；准备健康、真实Cookie/CSRF只读检查和失败回切操作。

回滚：恢复原order/gateway镜像和配置、停止新support流量；保留新建support卷及014表用于审计，不DROP表、不回滚业务数据。上线期间若产生新工单，旧Java不可管理它们，需要暂停新工单流量并安排处理；故仅镜像回退不是全部业务回滚。

本包尚未在云端加载、备份、执行迁移或切流。下一步使用固定标签在隔离测试栈做组合配置验收，并核对云端配置差异；随后准备可审查的发布与回滚结果。整体验收矩阵仍未满足生产完成。
