# 03 - 配置格式规范

## 1. 概述

每站一份配置，格式为 JSON（或 YAML，由实现统一二选一）。文件路径：`config/sites/<site_id>.json`。  
Pipeline 与 registry 通过 `site_id` 加载对应文件，解析函数（list_parser / detail_parser）可只读传入的 config 对象，不直接读文件。

---

## 2. 配置顶层结构

```json
{
  "site_id": "lululemon",
  "display_name": "Lululemon",
  "brand": "lululemon",
  "base_url": "https://shop.lululemon.com",
  "list": { ... },
  "detail": { ... },
  "fetch": { ... },
  "throttle": { ... }
}
```

| 顶层 key | 类型 | 必填 | 说明 |
|----------|------|------|------|
| `site_id` | string | 是 | 与文件名一致，用于注册表与输出命名 |
| `display_name` | string | 否 | 展示用名称 |
| `brand` | string | 是 | 与 02-schema 中 `brand` 一致 |
| `base_url` | string | 否 | 站点根 URL，用于相对链接补全 |
| `list` | object | 是 | 列表页相关 |
| `detail` | object | 否 | 详情页相关；不配则视为不拉详情 |
| `fetch` | object | 是 | 请求方式与通用行为 |
| `throttle` | object | 否 | 延迟与重试 |

---

## 3. list 配置

```json
{
  "list": {
    "url": "https://shop.lululemon.com/c/women-we-made-too-much/n16o10z8mhd",
    "url_tpl": "https://shop.lululemon.com/c/women-we-made-too-much/n16o10z8mhd?page={page}",
    "pagination": {
      "type": "page_param",
      "param_name": "page",
      "first_page": 1,
      "max_pages": 5
    },
    "selectors": {
      "product_container": "div.product-tile",
      "link": "a.link",
      "name": "h3.product-tile__product-name",
      "price": "span.price"
    }
  }
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `list.url` | string | 与 url_tpl 二选一 | 单页列表 URL（不分页时用） |
| `list.url_tpl` | string | 与 url 二选一 | 带占位符的 URL，如 `{page}`、`{offset}` |
| `list.pagination` | object | 分页时必填 | 见下表 |
| `list.selectors` | object | 否 | 供 list_parser 读取的 CSS 选择器；parser 可完全自定义不读此块 |

**pagination 子结构：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `type` | string | `page_param` \| `offset_param` \| `scroll` |
| `param_name` | string | 分页参数名，如 "page"、"offset" |
| `first_page` | number | 第一页页码或 offset 值 |
| `max_pages` | number | 最多抓取页数（防无限） |
| `scroll` 时 | - | 可选 `wait_selector`、`max_scrolls` 等，与 fetch 行为配合 |

---

## 4. detail 配置

```json
{
  "detail": {
    "fetch": true,
    "link_from_list": "product_link",
    "wait_selector": "div.product-detail",
    "timeout_ms": 15000
  }
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `detail.fetch` | boolean | 否 | 是否拉详情，默认 true（若存在 detail 块） |
| `detail.link_from_list` | string | 否 | 列表项中用于请求详情的字段名，默认 "product_link" |
| `detail.wait_selector` | string | 否 | Playwright 等待的选择器 |
| `detail.timeout_ms` | number | 否 | 详情页超时（毫秒） |

---

## 5. fetch 配置

```json
{
  "fetch": {
    "mode": "playwright",
    "headless": true,
    "wait_after_load_ms": 2000,
    "scroll": {
      "enabled": true,
      "wait_selector": "div.product-tile",
      "max_scrolls": 10
    }
  }
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `fetch.mode` | string | 是 | `playwright` \| `requests` |
| `fetch.headless` | boolean | 否 | 仅 Playwright 有效 |
| `fetch.wait_after_load_ms` | number | 否 | 页面加载后等待时间（ms） |
| `fetch.scroll` | object | 否 | 是否滚动加载；`enabled`、`wait_selector`、`max_scrolls` 等 |

---

## 6. throttle 配置

```json
{
  "throttle": {
    "delay_min_ms": 1000,
    "delay_max_ms": 3000,
    "retry_times": 2
  }
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `throttle.delay_min_ms` | number | 请求间隔下限 |
| `throttle.delay_max_ms` | number | 请求间隔上限 |
| `throttle.retry_times` | number | 失败重试次数 |

---

## 7. 示例：单页无分页、不拉详情

```json
{
  "site_id": "chanel",
  "brand": "chanel",
  "base_url": "https://www.chanel.com",
  "list": {
    "url": "https://www.chanel.com/my/fashion/ready-to-wear/"
  },
  "fetch": { "mode": "playwright" },
  "detail": { "fetch": false }
}
```

---

## 8. 配置与代码的边界

- **只改配置即可生效**：URL、分页参数、选择器名、超时、延迟、是否详情等。
- **需改代码（sites/xxx.py）**：DOM 结构复杂、需正则或多步解析、站点用 API 返回 JSON 等；parser 内可读取 config 中的 `list.selectors` 等，也可完全自定义逻辑。
