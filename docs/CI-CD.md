# 自动审核与自动部署

2026-12-08，负责人AI，关联G08/D09/T108。两个项目复用同一发布协议，各自维护工作流。

## 正常发布流程

1. 建分支并提交PR。GitHub托管Linux运行测试、构建和Gitleaks密钥扫描；PR不连接生产SSH、不使用生产数据库或模型密钥。
2. 主分支要求检查通过，禁止强推和删除。自动审核目前是确定性的测试和安全检查，不代表已经人工或大模型逐行审查。
3. main运行成功后，从该提交源码构建镜像。Trivy拦截存在修复版本的CRITICAL漏洞；HIGH漏洞仍需持续处理，扫描不代表无漏洞。
4. 镜像按40位提交SHA命名，生成数据库迁移校验和及归档SHA256。上传Actions前使用独立Secret加密镜像包；发布作业解密，经固定主机公钥的专用SSH用户传送。
5. production仅接受受保护分支。`DEPLOY_ENABLED=true`才执行自动部署。两个仓库共用服务器文件锁，避免小内存主机同时发布。
6. root持有的固定发布入口校验项目、SHA、镜像标签、包校验和及数据库版本。沿用各服务现有Compose文件、环境变量、网络、TLS与卷，仅替换业务镜像；数据库、Redis、MQ、证书服务不重建。
7. Compose健康检查及15秒稳定性检查失败时，逆序恢复已经尝试更新的业务服务镜像，私有`result.json`记录回退失败。学习平台app新增实际数据库健康接口检查；无健康接口的worker/relay仅检查持续运行与重启计数，不能替代完整后台任务验收。

## 首次启用与数据库门禁

首次开关默认关闭。先检查PR和main构建结果，再确认Git提交确实包含线上全部增量修补。商城当前工作区有既有未提交修补，不能直接用旧HEAD重建覆盖线上。同步基线、验证构建和回退后再打开对应仓库开关。

当前自动发布要求生产已应用迁移名称及SHA256与发布包**完全一致**。新迁移、旧迁移改写、生产存在仓库外迁移，都会以`SCHEMA_GATE`拒绝发布，且在镜像加载/容器替换前停止。不会自动seed、自动覆盖库存、自动降级SQL。含迁移的版本先在隔离预发布库验证迁移与应用兼容性、做可恢复备份，再受控迁移生产；后续应用发布才可进入自动流程。

启用后main通过即发布，无需每次审批；不设置自动合并PR。需要暂停时关闭仓库变量：

```bash
gh variable set DEPLOY_ENABLED --repo BluesABC/seckill-mall --body false
gh variable set DEPLOY_ENABLED --repo BluesABC/learning-workbench --body false
```

确认首次基线与main检查后将对应值改为true，并从Actions运行工作流。禁止通过删除数据库门禁来绕过版本不一致。

## 配置与运维

仓库变量：`DEPLOY_HOST`、`DEPLOY_PORT`、`DEPLOY_USER`、`DEPLOY_ENABLED`。Secrets：`DEPLOY_SSH_KEY`、`DEPLOY_KNOWN_HOSTS`、`RELEASE_BUNDLE_KEY`；商城另有`KNOWLEDGE_RELEASE_B64`，只包含实际评测绑定的索引及门禁摘要，不包含评测聊天正文。知识代码/索引/模型变动需要重新评测，不能伪造新报告。

服务器用户`deploy-mall`和`deploy-learning`各用独立密钥，不加入docker组。sudo仅能启动本项目固定发布入口；上传目录按项目隔离。root入口为`/usr/local/lib/project-deploy.py`，结果保存在`/var/lib/project-deploy/releases/<项目>-<SHA>/result.json`。同一SHA尝试过后拒绝重试，避免覆盖第一次失败证据；修复后提交新SHA。发布中断开SSH会继续服务器任务，先查结果再发新版本。

服务器保留旧镜像和配置用于回退。成功加载后删除root归档副本；上传目录与历史镜像仍需按磁盘监测受控清理，不能使用全局`docker system prune`影响其他项目。Actions加密包保留7天、检查证据14天。密钥轮换需分别更新GitHub Secret及服务器authorized_keys；更新加密Secret后旧Actions归档不能用新密钥解密。

发布不是零停机或高可用：当前为单机Compose逐服务替换。未增加云费用或购买新云服务。尚未自动执行数据库备份/迁移、故障注入或容量压测，不把CI通过称为这些能力验收。

## 验证

WSL/Linux入口：`python3 -m unittest discover -s ci -p 'test_*.py' -v`，覆盖非法版本/镜像/符号链接、额外归档标签、数据库漂移在写操作前拒绝，以及部分发布失败的逆序回退。工作流用固定提交版本的Actions，权限仅contents:read，不用pull_request_target运行PR代码。

商城复用`test-wsl.sh --all`的骨架检查、客服pytest和隔离干净卷的S6真实MQ/数据库/浏览器验收；S6不等于高并发/HA门禁。学习平台复用`npm run check`与独立PostgreSQL/浏览器测试。CI清理仅针对GitHub临时runner自己创建的`seckill-mall-ci`卷，生产入口没有down或删卷命令。

参考：[GitHub Actions安全建议](https://docs.github.com/en/actions/reference/security/secure-use)、[Gitleaks官方镜像](https://github.com/gitleaks/gitleaks/pkgs/container/gitleaks)。


2026-12-08 扫描策略补充：订单/C++/前端镜像在PR的S6之后扫描，主分支另构建并扫描受控知识制品的客服镜像。两项Spring视图告警的当前配置适用性判断、2027-01-07到期日及代码边界门禁见[安全评估](SECURITY-EXCEPTIONS.md)；不可将有精确豁免的扫描结果称为依赖无漏洞。


## 流水线效率、回滚演练与 AI 审核

- GitHub 托管 runner 使用 BuildKit 分服务缓存（GitHub Actions cache），按业务镜像独立 scope。商城 Java 和 Node 依赖缓存按 pom.xml 与锁文件配置，客服只缓存公开依赖阶段，私有知识制品加载后的完整镜像只通过加密归档流转。学习平台复用已经过容器冒烟验收的同一镜像完成漏洞扫描、归档和发布，避免重复构建。缓存失效时重新构建和扫描。
- `ci/test_rollback_docker.py` 分别在隔离 Compose 项目创建两服务、故障候选和持久卷，运行实际发布入口的镜像替换、健康等待及逆序回退逻辑，核对旧镜像 ID、healthy 和卷内哨兵。数据库/仓库预检使用隔离数据，演练不连接生产数据，且仅清理本次创建的容器、镜像标签和卷。
- `AI Review` 在成功的 PR 检查后由受信任默认分支的 workflow_run 自动执行，也支持手动指定已有 PR。只读取同仓受信任贡献者的公开差异，校验提交 SHA，限制 60 KB 输入，使用 DeepSeek Flash 生成 JSON 评审。结果作为 PR head 的独立建议检查，API 失败标记失败，模型问题须人工核实，已有确定性合并门禁保持。受保护 ai-review 环境保存模型密钥，审核流程不 checkout 或执行 PR 代码，只读内容及 PR，并允许写入检查结果。

<!-- Automated review acceptance fixture; no production changes. -->
