# 客服运行检查（2026-11-20）

T083，AI，进行中；耗时未记录。

## 已实现

- GET /health/live 仅表示进程存活。
- GET /health/ready 初始化状态结构并检查可写事务、订单 /health/ready（2秒HTTP超时）；依赖异常返回503及固定错误，不泄漏内部异常。返回 model_configured 区分无模型降级配置，不主动调用付费模型。
- HTTP中间件生成X-Request-ID，响应no-store；结构化 support_request 日志只有服务端ID、路由模板、状态码及elapsed_ms，不包含查询参数、正文或令牌。
- 历史查询保留上游401/403/429，其他依赖异常503。

## 验证

WSL2 6.18.58.1、Python3.12.3：
`build/wsl/support-venv/bin/python -m pytest src/support -q`
退出0，32 passed（17.93秒）。证据 [日志](wsl/support-operations-unit.log)。TestClient+HTTP替身覆盖健康、依赖断开、存活独立及敏感参数/令牌未进入应用日志。

## 上线边界

Docker healthcheck当前仍用live避免订单故障触发无效重启；发布流量门禁应另轮询ready。网关未公开健康端点，内部探针访问support:8090。没有部署监控采集器、告警渠道或付费模型可用性探测；请求级日志尚不替代模型/工具分段指标。实际Docker运行与真实依赖故障演练未运行，本报告不证明生产监控已经落地。
