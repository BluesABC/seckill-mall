# 自动交付验证记录

2026-12-08，T108，负责人AI；耗时未记录。

## 已实测

- WSL2 Ubuntu 24.04.4、Linux 6.18.58.1-microsoft-standard-WSL2、Python 3.12.3：`python3 -m unittest discover -s ci -p 'test_*.py' -v`通过14项（发布门禁11、知识评测制品恢复3）。先前日志11项见wsl/ci-delivery.log；新增3项在本轮终端实测通过。
- WSL客服：`build/wsl/support-venv/bin/python -m pytest src/support -q`通过66项。
- actionlint 1.7.12校验两套工作流通过；Bash语法检查通过；Gitleaks 8.30.1扫描包含最新修补的商城源码及学习平台源码通过。商城只精确豁免两个已核对的示例幂等/消息ID，不豁免整目录。
- 历史知识评测制品恢复后，使用Git提交代码进行真实`validate_gate`通过；只恢复已评测源码的原始换行字节，内容变化仍要求重评测。
- 云服务器Python 3.11.6、Compose v5.7.0：两项目现有服务Compose路径预检通过；生产19个MySQL迁移/8个Prisma迁移与本地校验和完全相等。
- 专用SSH登录成功；非法SHA被拒绝；商城账号尝试执行学习平台发布被sudo拒绝。未加入docker组，密钥禁止PTY与转发。
- 首次发布前创建MySQL、PostgreSQL及客服SQLite私有备份；检查gzip/pg_restore目录和SHA256。未把备份导回生产验证，不称恢复演练通过。

## GitHub实际运行

- 商城初轮[Delivery 48062693085](https://github.com/BluesABC/seckill-mall/actions/runs/48062693085)通过：基础检查、客服pytest及S6干净卷真实MQ/数据库/浏览器验收。
- 学习平台[Check 48062704993](https://github.com/BluesABC/learning-workbench/actions/runs/48062704993)通过完整check；PR已合并，main首个制品与部署运行中。
- 商城最新本地修补纳入后，48064495550被文档链接检查正确拦截：本报告当时尚未创建。补齐报告后复跑，不跳过链接检查。主工作区既有改动保留，发布分支采用用户确认的本地最新基线。

## 发布状态与边界

学习平台自动开关已开启；商城待最新基线完整检查后启用。当前记录不代表首次真实部署已成功，最终状态以Actions和服务器私有result.json为准。回退算法通过单元测试，尚未完成云端真实故障回退演练；数据库版本改变会阻断自动发布，不能自动还原数据库。没有执行容量或高可用验收。

入口：[商城PR](https://github.com/BluesABC/seckill-mall/pull/1)、[学习平台PR](https://github.com/BluesABC/learning-workbench/pull/1)、[操作说明](../../docs/CI-CD.md)。
