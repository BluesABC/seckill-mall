# 在途停止与客户端断连

2026-11-20，T088。新镜像已部署至独立support-lab，停止宽限120秒、Uvicorn graceful110秒。

WSL命令分别为 `build/wsl/support-venv/bin/python tests/support_graceful_live.py` 与 `... tests/support_disconnect_live.py`，均退出0。

- 通过queue阶段日志确认真实模型请求已进入执行、HTTP future尚未完成，然后docker stop -t120。原HTTP正常完成且业务无error，容器退出码0；docker start后历史可查。停止与请求完成4058.41毫秒。
- 客户端读取超时0.5秒后关闭原等待，不重发请求；通过认证历史只读轮询，最终只持久化1轮且无业务error。

证据wsl/support-graceful-real.json/log、support-disconnect-real.json/log和support-graceful-deploy.log。未删除卷、未更改其他项目。测试为普通订单只读查询；不能等同强杀、主机宕机、写操作未知结果恢复、50等待者同时重启或生产RTO保证。
