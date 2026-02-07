# Gucci / Prada / Fendi / MiuMiu 为何 0 结果

## 实际错误

| 站点 | 错误类型 | 说明 |
|------|----------|------|
| **Gucci** | `Page.goto: Timeout 15000ms exceeded` | 列表页在 15 秒内未触发 `domcontentloaded`，导航超时 |
| **Prada** | 同上 | 同上 |
| **Fendi** | 同上 | 同上 |
| **MiuMiu** | `net::ERR_CONNECTION_RESET` | 连接被服务器主动断开（常为反爬/拒绝自动化） |

## 原因分析

1. **Gucci / Prada / Fendi（导航超时）**
   - 默认用 `wait_until="domcontentloaded"`，即要等 DOM 解析完、部分脚本执行。
   - 这几站前端重、可能有国家/地区选择、Cookie 同意页或反爬检测，在 Playwright 无头环境下一直不完成加载，导致 15 秒内不到 `domcontentloaded`。
   - 也可能是服务器对自动化 UA 响应极慢或返回的页面故意不完成加载。

2. **MiuMiu（连接重置）**
   - `ERR_CONNECTION_RESET` 表示 TCP 连接被对端关闭。
   - 常见原因：检测到自动化/爬虫后直接断连；或与 TLS/代理有关（已用 `--disable-http2` 排除部分 HTTP/2 问题）。

3. **解析层**
   - 这 4 站目前都用**通用列表解析**（无站点专属选择器），依赖 `[data-product-id]`、`.product-card` 等常见结构。
   - 即便能拿到 HTML，若页面是 SPA、class 被混淆或结构不同，仍可能解析出 0 条。但当前是**先卡在导航/连接**，还没到解析阶段。

## 已做配置调整（可再试）

- 为这 4 站单独提高 **`goto_timeout_ms`**（如 30s），并改用 **`wait_until="commit"`**，只等“首字节响应”，减少因长时间不触发 `domcontentloaded` 而超时的概率。
- 若仍超时或 MiuMiu 仍被重置，需要：
  - 考虑 **stealth / 真人 UA**、**代理** 或 **有头浏览器**（`headless: false`）降低检测；
  - 或改用 **Bright Data 等第三方爬虫** 专门抓这几站。
