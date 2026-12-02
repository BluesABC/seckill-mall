# 商城登录与账号安全

普通登录支持注册、账号密码、会话过期后的页面恢复。头像菜单提供修改密码和退出所有设备。管理权限由服务端检查，普通账号不能进入管理接口。

## HTTPS 浏览器会话

标准启动脚本会在配置 TLS 目录后叠加 `deploy/compose.tls.yml`。运行 `bash scripts/stack.sh up` 前，设置 `MALL_TLS_DIR` 为含 `cert.pem`、`key.pem` 的绝对目录。默认 HTTPS 回环端口 18443。公网证书应覆盖实际访问域名，并由部署方管理续期。生产入口只对外开放 HTTPS，HTTP 回环入口用于本地脚本。

HTTPS 登录将凭据放入 `__Host-mall` Cookie。Cookie 使用 Secure、HttpOnly、SameSite=Strict。前端只保存本次浏览器会话的随机标识，网关要求该标识与 Cookie 匹配才转发凭据。携带浏览器标志的写请求须来自商城同源。Java 与 C++ 继续验证同一个 Redis 会话。HTTP 回环演示与显式 Bearer 客户端兼容。

改密及全部设备退出使用用户行锁和 Redis 原子撤销。已通过鉴权的在途操作仍可完成。隔离验收使用单机 Redis。默认异步复制和 Sentinel 切换期间的撤销需另做故障验收。

## 邮箱找回和管理员二次验证

普通用户从头像菜单验证找回邮箱，需再次输入当前密码。系统通过 SMTP 发送短期一次性链接，数据库保存链接摘要。找回请求对已绑定和未知邮箱给出相同响应。重置成功会撤销旧会话和旧链接。管理员账号使用二次验证及恢复码。

SMTP 采用 Spring Boot 邮件配置。设置 `SPRING_MAIL_HOST`、`SPRING_MAIL_PORT`、`MALL_ACCOUNT_MAIL_FROM` 与 `MALL_ACCOUNT_ORIGIN`，并按邮件服务商要求配置认证和 TLS。邮箱找回须在 HTTPS 下使用。隔离环境使用 Mailpit 截收邮件。[Spring Boot 邮件配置](https://docs.spring.io/spring-boot/reference/io/email.html) · [Mailpit Docker 文档](https://mailpit.axllent.org/docs/install/docker/)

管理员在 HTTPS 个人信息中设置二次验证。部署方需提供 Base64 编码的 32 字节 `MALL_ADMIN_MFA_KEY`，用于加密认证器密钥。已有绑定时丢失密钥会导致认证失败，应按部署密钥管理制度备份。启用后须重新登录，认证器验证码与恢复码均只可使用一次。恢复码在启用成功时显示，应保存在安全位置。成功登录、改密、启用二次验证、使用恢复码及管理员启停账号写入 `admin_auth_audit`。当前管理员自行启用，部署前应逐一检查管理员账号是否已启用。启用后运行 renew-demo 时，须为该次运行临时设置 MALL_ADMIN_MFA_CODE 为新生成的六位验证码。 [RFC 6238](https://www.rfc-editor.org/rfc/rfc6238)

## 微信网站登录

设置 `MALL_WECHAT_LOGIN_APP_ID`、`MALL_WECHAT_LOGIN_APP_SECRET` 与 `MALL_WECHAT_LOGIN_ORIGIN`，回调路径为 `/api/auth/wechat/callback`。真实启用须使用审核通过的网站应用、已配置的 HTTPS 回调域名和本机密钥。普通用户在个人信息输入当前密码后绑定。一个微信身份只能绑定一个普通商城账号，首次未绑定时引导使用原账号登录。授权请求绑定浏览器，状态有效期为五分钟，回调只可使用一次。

启用真实扫码时，在微信开放平台的网站应用中设置授权回调域，例如 `shop.example.com`。在部署机的 `deploy/.env.stack` 中配置该网站应用的 AppID 和 AppSecret，并将 `MALL_WECHAT_LOGIN_ORIGIN` 设为 `https://shop.example.com`。浏览器从同一个域名打开商城，完整回调地址为 `https://shop.example.com/api/auth/wechat/callback`。

部署后先在该 HTTPS 域名访问 `/api/auth/wechat/config`，确认返回 `enabled: true` 和 `fixture: false`。然后用普通账号登录，从个人信息输入当前密码并用真实微信扫码绑定。退出商城后，通过“微信扫码登录”再次扫码，确认进入同一个账号。配置检查只能确认真实模式已启用，真实扫码结果以这次联调为准。

隔离验收叠加 `deploy/compose.wechat-login-test.yml`，页面明确标出本地演练。该环境使用测试身份和本地授权替身。微信开放平台的真实扫码、域名校验和回调仍需商户侧应用资料。

## 隔离验收

在 WSL 根目录运行 `bash scripts/test-account-wsl.sh`。依赖 Docker Compose、OpenSSL、WSL 原生 Node 与已安装的 Playwright Chromium。脚本生成独立 Compose 项目、数据库、证书与管理员密钥，验证后清理本次测试容器及卷。回环端口 18179、18443、18025 和 18086 需空闲。验收中的测试证书、密钥和邮箱只用于隔离环境。
