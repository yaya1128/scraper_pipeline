# 04 - 注册表契约

## 1. 注册表职责

- **URL → site_id**：根据请求 URL（或 host）解析出应使用的 `site_id`。
- **site_id → 配置**：加载该站的 config（如 `config/sites/<site_id>.json`）。
- **site_id → 函数引用**：返回该站的 `list_parser`、可选的 `detail_fetcher`、可选的 `detail_parser`；若未注册则使用 Pipeline 内默认行为（如仅列表、通用请求）。

Pipeline **只**通过注册表获取「当前站点的 config + 函数」，不在 Pipeline 内写 `if site_id == "xxx"`。

---

## 2. URL → site_id 的解析规则

- **输入**：用户传入的 URL（如 `https://my.louisvuitton.com/eng-my/women/...`）或 (site_id, page) 等参数。
- **输出**：`site_id`（string），用于后续加载配置与函数。
- **规则建议**：
  - 从 URL 提取 host（去掉 `www.`），用预置映射表得到 site_id，例如：
    - `my.louisvuitton.com` → `louisvuitton`
    - `www.chanel.com` → `chanel`
    - `shop.lululemon.com` → `lululemon`
    - ……
  - 若用户直接传 `site_id`（如 CLI `--site louisvuitton`），则不再解析 URL，直接使用该 site_id。
- **配置方式**：映射表可放在 registry 模块内，或放在 `config/sites/host_to_site.json` 等，由实现决定。

---

## 3. site_id → 配置

- **行为**：给定 `site_id`，加载 `config/sites/<site_id>.json`（或等价路径），返回一个 **dict**（或配置对象）。
- **契约**：该 dict 符合 **03-config-format** 的顶层结构；Pipeline 与 parser 只读键值，不假定未在 03 中声明的键存在。

---

## 4. site_id → 函数引用（每站 API）

每站提供并注册的函数如下。命名与签名需遵守下列契约，以便 Pipeline 统一调用。

### 4.1 list_parser（必选）

- **作用**：从列表页 HTML 或 JSON 中解析出商品列表（每项至少含 `product_name`, `product_link`, `brand`，及可选的 `sale_price`, `regular_price` 等）。
- **签名**：
  - 输入 1：`raw` — 列表页内容。类型为 **BeautifulSoup**（若为 HTML）或 **dict/list**（若为 JSON）。
  - 输入 2：`config` — 该站配置 dict（03 格式）。
  - 输出：**List[dict]**，每个 dict 为一条列表项，字段名尽量与 02-schema 一致（或由 normalize 做映射）。
- **约定**：若列表页无商品（如落地页、反爬），返回空列表 `[]`；不抛异常，异常由 Pipeline 捕获并记录。

### 4.2 detail_fetcher（可选）

- **作用**：当该站详情页需要**特殊请求方式**（不同域名、API、Header、Cookie 等）时使用；若不注册，Pipeline 使用**通用** Playwright/requests 拉取 `product_link`。
- **签名**：
  - 输入 1：`url` — 详情页 URL（string）。
  - 输入 2：`context` — Pipeline 传入的上下文（如 browser、cookies、session），类型由实现约定（如 dict 或专用 Context 对象）。
  - 输出：**str**（HTML）或 **dict**（JSON），供 detail_parser 消费。
- **约定**：请求失败时可返回 `None` 或抛异常；Pipeline 对 `None` 或异常做降级（如保留列表数据、详情字段为 null）。

### 4.3 detail_parser（可选）

- **作用**：从详情页 HTML 或 JSON 中解析出单条商品的补充字段（如 description、image_url、color_list、rating 等）。
- **签名**：
  - 输入 1：`raw` — 详情页内容。类型为 **BeautifulSoup**（若为 HTML）或 **dict**（若为 JSON）。
  - 输入 2：`config` — 该站配置 dict。
  - 输出：**dict**，为单条商品的**部分字段**（与 02-schema 子集一致），用于与列表项合并。
- **约定**：若解析失败或无法识别页面，返回空 dict `{}`；不抛异常。

### 4.4 normalize（可选，每站）

- **作用**：当该站 list_parser / detail_parser 产出字段名或结构与 02-schema 不一致时，由 normalize 做**最后一步映射**（如 `title` → `product_name`、价格字符串 → 整数）。
- **签名**：
  - 输入：`item` — 已合并的列表+详情 dict（可能含 raw 或站点特有键）。
  - 输出：**dict**，符合 02-schema 的单条记录。
- **约定**：若不注册，Pipeline 使用 **core/normalize.py** 的通用默认映射（按 02-schema 键名直接透传或简单重命名）。

---

## 5. 注册表暴露的接口（建议）

实现时，registry 模块至少提供：

- **`get_site_id_from_url(url: str) -> str | None`**  
  从 URL 解析 site_id；无法识别时返回 `None`。
- **`get_config(site_id: str) -> dict`**  
  加载该站配置；文件不存在时抛异常或返回空 dict（由实现约定）。
- **`get_parsers(site_id: str) -> dict`**  
  返回：
  ```python
  {
    "list_parser": Callable,   # 必选
    "detail_fetcher": Callable | None,
    "detail_parser": Callable | None,
    "normalize": Callable | None,
  }
  ```
  若某站未注册 `detail_fetcher` / `detail_parser` / `normalize`，对应键为 `None`，Pipeline 使用通用逻辑或跳过详情/归一化。

---

## 6. 注册方式（实现建议）

- **方式 A**：在 `registry.py` 中维护一个 dict，如 `SITES = { "lululemon": {"config_ref": "lululemon", "list_parser": sites.lululemon.list_parser, ...}, ... }`；新增站点时在 `SITES` 中加一项，并维护 URL→site_id 映射。
- **方式 B**：`config/sites/` 下存在 `<site_id>.json` 即视为该站已启用；`sites/<site_id>.py` 必须存在并实现 `list_parser`；registry 通过 `importlib` 动态 import `sites.<site_id>`，取其中的 `list_parser`、`detail_parser`、`detail_fetcher`、`normalize`（若存在则注册）。  
两种方式二选一或组合（如配置驱动 + 显式注册表），只要满足上述契约即可。

---

## 7. 与 Pipeline 的调用顺序

1. 入口传入 URL 或 (site_id, params)。
2. Registry：URL → site_id（或直接用传入的 site_id）。
3. Registry：site_id → config；Pipeline 加载 config。
4. Pipeline：按 config 拉取列表页 → 调用 **list_parser(raw, config)** → 得到列表项。
5. 若 config 中 detail.fetch 为 true：对每条列表项取 product_link，用 **detail_fetcher**（若注册）或通用 fetch 拉详情 → 调用 **detail_parser(raw, config)** → 合并到列表项。
6. 对每条合并后的项，调用 **normalize(item)**（若注册）或通用 normalize → 得到 02-schema 记录 → 输出/存储。

以上为「设计文件」阶段的四份文档，实现时以本契约为准。
