# 优惠券页面云端更新

2026-12-03（Asia/Shanghai）。本次仅发布App导航与CouponWallet查询反馈修复。

WSL类型检查、Vite构建及coupons-ui浏览器fixture通过（1440/768/390）。云端以原gateway镜像为基础覆盖相同已验证静态资源，上传SHA256核对后构建并只重建gateway，Compose等待健康成功；旧镜像与images-before.json保留。服务器本地TLS域名健康检查及静态资源入口文字检查通过。具体镜像和备份路径见COUPONS-cloud-feedback-release.json。

重要限制：云端MySQL查询coupon%表为空，优惠券接口预检500；云端优惠券后端尚未上线。本次页面发布不表示云端可以领券，需另行部署015–019迁移及匹配的Java/C++/relay后端，完成数据备份和全链路验收。没有在此次UI更新中隐含执行生产数据库迁移。

本机其他未提交的后端、Redis及验收改动仍保留，未混入本次UI提交。耗时未记录。
