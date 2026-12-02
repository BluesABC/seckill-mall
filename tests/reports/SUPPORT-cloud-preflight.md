# 现有云服务器客服发布预检

2026-11-20，AI，T074/T091进行中。用户指定现有商城云服务器；本轮仅只读访问。

- SSH按现有known_hosts严格验证、BatchMode连接成功。部署目录/opt/seckill-mall，Compose项目seckill-mall-cloud，原TLS和domain-http仍健康。
- 服务器3.6GiB内存、当时MemAvailable约560MiB，另有其他项目；不得停用其他项目或据本机50人测试宣称云端容量达标。隔离客服容器当时约117MiB，云端仍须测峰值与资源预算。
- 云端没有Python客服服务；目录是镜像/配置部署，无.git和scripts/sql。不能git pull或假设本地迁移已在云端应用。
- 当前order/gateway镜像ID与挂载目标记录于SUPPORT-cloud-preflight.json；未读取env内容、未改账号、未发布新镜像。

发布前必须完成：只读核对DB迁移和现有业务模式；生成固定版本Java/客服/网关镜像及SHA256清单；备份现有部署配置和数据库，定义迁移后回滚边界；准备support专用模型配置并保留domain TLS覆盖层；评估资源预算；在隔离预发布验证同样组合。现有镜像ID只是回滚依据，不等于回滚演练通过。

本轮命令 python scripts/support-cloud-preflight.py 退出0，生成无密钥预检JSON。尚未授权/执行云端交易测试或新版本切流。最终发布须在具体变更与回滚结果可审查后处理。
