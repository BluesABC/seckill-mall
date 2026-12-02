# T104 本机客服商品图与加购恢复

日期：2026-12-02（Asia/Shanghai）

范围：本机 `http://localhost:18080`，Docker Compose 项目 `seckill-mall-stack`。未修改云端/生产环境。

## 现象

1. 客服返回鞋款卡片时只显示文字，没有商品照片。
2. 点击“确认加购”后，普通购物车 `#/shop/cart` 没有新增商品。

## 根因

1. 网关容器运行的是旧前端镜像 `seckill-mall-web:local`（镜像 `dc41aaf56d65`，`index-CfhkoL81.js`）。该构建不含 `product-picture` 图片元素和 `cart_choice` 客服确认流程；商品卡只渲染文字，加购走旧的前端直连 `PUT /api/shop/cart`。
2. 订单容器运行的是中间版本 `seckill-mall-order:local`（镜像 `54f18290fdff`）。其 `Retail.putCart` 无条件执行 `Input.fields(b,"skuId","quantity","mode")`，旧前端只发送 `{skuId,quantity}`，因此返回 `400 INVALID_ARGUMENT`。当前源码已改为仅在请求带 `mode` 时校验该字段。
3. 主栈未启用 `deploy/compose.support.yml`，`/api/support/chat` 落到 Java 回退实现，没有 Python Agent 的 `cart_choice` 与确认加购流程。

## 处理

- 在 WSL 使用本地 Maven 依赖离线构建当前 `src/order`，`mvn -o -B verify` 通过；确认新 `Retail.putCart` 先判断 `mode` 是否存在。
- 以旧订单镜像为基座，替换当前 `order.jar` 与当前 `src/seckill/lua`（包含 `coupon_result.lua`），生成 `seckill-mall-order:local`（镜像 `d81ef8c08a15`）。
- 将已构建的 `seckill-mall-gateway:chat-ui`（镜像 `154c43764757`，包含 `product-picture` 与 `cart_choice`）标记为 `seckill-mall-web:local`。
- 保留回退标签：`seckill-mall-order:pre-cart-fix`（`54f18290fdff`）、`seckill-mall-web:pre-chat-fix`（`dc41aaf56d65`）。
- 使用 `compose.yml + compose.sentinel.yml + compose.support.yml` 重建 `support/order/gateway`；未执行 `down -v`，未替换或清空 MySQL/Redis/support 数据卷。

## 验证

- Java：`mvn -o -B verify`，27 项测试通过，0 失败。
- 接口：
  - `PUT /api/shop/cart {"skuId":"22","quantity":"1"}` → `200 {"status":"SAVED"}`；`GET /api/shop/cart` 返回该 SKU 及 `imageUrl`。
  - `POST /api/support/chat`（“推荐跑步鞋 42码”）→ 3 个商品项，均含 `imageUrl`（如 `/assets/shoe-run-v1.webp`）。
  - `cart_choice` → 返回确认串；提交 `confirmation` → `已加入购物车。`；再次 `GET /api/shop/cart` 仍包含该 SKU。
- 浏览器（Windows Edge + Playwright 1.56.1，headless，`127.0.0.1:18080`）：
  - 商品卡 `.product-picture` 可见且 `naturalWidth > 0`；
  - 点击“确认加购”后按钮变为“已加入购物车”；
  - `#/shop/cart` 出现对应商品行，图片 `naturalWidth > 0`；
  - 页面无 `pageerror`。
- 容器：`order/gateway/support` 均为 `healthy`。

证据：

- [接口结果](wsl/support-cart-fix.json)
- [浏览器截图](wsl/support-cart-fix.png)
- [浏览器输出](wsl/support-cart-fix-browser.log)

## 边界与后续

- 本次只恢复本机栈；云端部署未改动。
- Docker 镜像仓库镜像当前返回 403/EOF，无法全量重建 `node/nginx/maven` 基础镜像；本次使用本地基座补丁。后续若执行 `bash scripts/stack.sh up` 全量构建，需要先恢复可用的 Docker Registry，或继续使用 `--no-build` 的已构建镜像。
- 未新增数据库迁移，未修改商品/库存数据；测试用户与购物车记录为本地演示数据。
