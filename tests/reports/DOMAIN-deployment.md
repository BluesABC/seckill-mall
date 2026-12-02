# T072 域名接入验收（2026-11-13）

- 服务器：OpenCloudOS 9.6，1.12.76.148，原 Compose 项目 seckill-mall-cloud。
- 域名：mall.zofolio.top，A 记录指向上述服务器。
- 复用现有镜像，仅重建 gateway，新增 domain-http；未迁移数据库、重建订单服务或清理卷。云端 Redis 仍为原单节点，不能把本机 Sentinel 拓扑视作云端现状。
- Let's Encrypt 正式证书签发成功，初始有效期至 2027-02-10。443 直接终止于原网关，保留 HTTPS Cookie、CSRF 和可信代理边界。
- 80 独立容器返回 308 到固定 HTTPS 域名。证书续期使用 standalone，pre/post hook 暂停/恢复 HTTP 跳转容器，HTTPS 保持运行；deploy hook 校验并 reload 网关。certbot-renew.timer 已启用。
- Windows 公网 HTTPS 证书校验成功、首页 HTTP 200。
- WSL2 Linux 6.18.58.1、Python urllib 默认 TLS 校验：首页、JS、CSS、商品目录均 HTTP 200；订单和秒杀健康接口均 ready=true。命令通过 PowerShell here-string 向 `wsl -e python3 -` 传入 urllib 检查脚本，退出码 0。
- 默认 admin/admin 登录被拒绝（401），未输出账户凭据。
- 本次仅验收域名、TLS、静态资源与只读接口，未重跑交易、支付、容量或高可用测试。支付能力继续以既有部署模式为准。
- 服务器 Linux 执行 `certbot renew --cert-name mall.zofolio.top --dry-run --run-deploy-hooks --no-random-sleep-on-renew` 退出 0，模拟续期成功，HTTP 跳转容器恢复，deploy hook 完成网关配置校验和 reload。
- Nginx 配置检查通过，但存在 worker_connections 2048 超过容器文件句柄软限制 1024 的警告，后续容量验证前需要处理。
