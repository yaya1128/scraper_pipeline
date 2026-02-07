# 9 站 URL 在项目中的位置

所有列表页 URL 都在 **`config/sites/<site_id>.json`** 里，键路径是 **`list.url`**（或分页时用 `list.url_tpl`）。

| 站点 | 配置文件路径 | JSON 内键路径 | 当前 URL |
|------|--------------|----------------|----------|
| lululemon | `config/sites/lululemon.json` | `list.url` | https://shop.lululemon.com/c/women-we-made-too-much/n16o10z8mhd |
| louisvuitton | `config/sites/louisvuitton.json` | `list.url` | https://my.louisvuitton.com/eng-my/women/lv-mirage/_/N-tnit7hz |
| chanel | `config/sites/chanel.json` | `list.url` | https://www.chanel.com/my/fashion/ready-to-wear/ |
| dior | `config/sites/dior.json` | `list.url` | https://www.dior.com/en_my/fashion/womens-fashion/ready-to-wear/all-ready-to-wear |
| gucci | `config/sites/gucci.json` | `list.url` | https://www.gucci.com/int/en/ca/women/ready-to-wear-for-women-c-women-readytowear |
| prada | `config/sites/prada.json` | `list.url` | https://www.prada.com/my/en/womens/ready-to-wear/c/10048MY |
| ysl | `config/sites/ysl.json` | `list.url` | https://www.ysl.com/en-my/ca/shop-women/ready-to-wear |
| balenciaga | `config/sites/balenciaga.json` | `list.url` | https://www.balenciaga.com/en-my/women/ready-to-wear-for-women |
| fendi | `config/sites/fendi.json` | `list.url` | https://www.fendi.com/my-en/woman/ready-to-wear |
| miumiu | `config/sites/miumiu.json` | `list.url` | https://www.miumiu.com/my/en/ready-to-wear/c/10216MY |

**修改 URL**：直接编辑对应 `config/sites/<site_id>.json`，改 `"list": { "url": "这里" }` 即可。

---

## 你遇到的现象和原因（不是 URL 写错）

- **lululemon 40、balenciaga 1**：URL 和页面结构都对得上，所以有数据。
- **gucci / prada / fendi / miumiu 报错 `net::ERR_HTTP2_PROTOCOL_ERROR`**：  
  是 **Chromium 和这些站点的 HTTP/2 兼容问题**，不是 URL 填错。同一 URL 在浏览器里能打开，但 Playwright 用 HTTP/2 访问时被服务器拒绝或异常。  
  处理方式：在启动浏览器时**关闭 HTTP/2**（见下）。
- **louisvuitton 报 “selector not found”**：  
  页面能打开，但当前配置里的商品选择器 `[data-product-id], .product-card, .product-item` 在该站 DOM 里不存在（结构不同或需滚动/点击后才出现）。
- **chanel / dior / ysl 数量为 0**：  
  页面能打开，但通用解析用的选择器在这些站上匹配不到商品，所以 `products` 为空。

总结：**URL 本身在文件里的位置就是上面表格；出问题主要是 HTTP/2 和选择器，不是 URL 没给对。**
