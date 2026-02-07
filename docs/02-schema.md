# 02 - 统一数据 Schema

## 1. 设计目的

- Pipeline 最终输出**一条商品**对应一条**统一结构**的记录，便于存储、下游分析或导出。
- 列表解析（list_parser）和详情解析（detail_parser）可先产出「站点原始结构」，再由归一化层映射到本 Schema；或直接在 parser 内产出与本 Schema 字段名一致的结构（由实现选择，见 04-registry-contract）。

---

## 2. 统一输出 Schema（单条商品）

所有站点最终输出的一条商品记录，字段定义如下。未标注「必填」的字段可为 `null` 或省略。

| 字段名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| `product_name` | string | 是 | 商品名称 |
| `product_link` | string | 是 | 商品详情页 URL（绝对） |
| `product_description` | string \| null | 否 | 商品描述（通常来自详情页） |
| `sale_price` | number \| null | 否 | 售价/促销价（数值，如 9900 表示 99.00） |
| `regular_price` | number \| null | 否 | 原价（数值，同上） |
| `currency` | string \| null | 否 | 货币代码，如 "USD"、"MYR" |
| `color_list` | string[] | 否 | 颜色种类列表，如 ["Black","White"] |
| `color_count` | number \| null | 否 | 颜色数量（整数），可与 color_list 长度一致 |
| `image_url` | string \| null | 否 | 主图 URL |
| `product_id` | string \| null | 否 | 站点内部商品 ID 或 SKU |
| `category` | string \| null | 否 | 品类/分类名 |
| `brand` | string | 是 | 品牌标识，与 site_id 或配置中 brand 一致 |
| `rating` | number \| null | 否 | 评分（如 4.5） |
| `rating_count` | number \| null | 否 | 评分人数 |
| `attributes` | array | 否 | 扩展属性列表，如 [{"name":"Size","value":"M"}] |
| `raw` | object | 否 | 可选：保留站点原始字段，便于排查或二次映射 |

---

## 3. 列表阶段最小产出（list_parser 输出）

list_parser 至少应产出每件商品的以下字段（名称与上表一致，或由 normalize 做字段映射）：

- `product_name`
- `product_link`
- `sale_price` / `regular_price`（若列表页有）
- `brand`（可从 config 注入）
- 其余可为 `null`

这样 Pipeline 在「仅列表、不拉详情」时也能输出可用结果。

---

## 4. 详情阶段补充字段（detail_parser 输出）

detail_parser 产出单条对象的**子集**，用于与列表记录合并。建议包含：

- `product_description`
- `image_url`
- `color_list` / `color_count`
- `rating` / `rating_count`
- `attributes`
- 以及列表页没有的 `sale_price` / `regular_price` 等

合并规则：列表记录 + 详情记录同名字段以**详情覆盖列表**（或约定以非 null 覆盖）。

---

## 5. 归一化层职责

- **core/normalize.py**：输入 = 列表项（含 list_parser 产出）+ 可选 detail_parser 产出；输出 = 符合上述统一 Schema 的一条记录。
- 若某站字段名与统一 Schema 不一致（如 `title` → `product_name`），在 normalize 中做字段映射；若某站需复杂逻辑（如价格字符串解析），可注册 per-site 的 `normalize` 函数（见 04-registry-contract），否则使用通用默认映射。

---

## 6. 类型与空值约定

- 数值价格：统一为**整数**（分/最小货币单位）或**浮点数**（元），项目内二选一并全文档说明；当前建议**整数**（分），与现有 Lululemon 行为一致。
- `color_list`：始终为**数组**；无颜色时 `[]`，不写 `null`。
- `attributes`：始终为**数组**；无则为 `[]`。
- 其他未提供字段：写 `null` 或键不存在均可，下游按「无则忽略」处理。

---

## 7. 批量输出格式

- Pipeline 一次运行（单站、单页或多页）的输出 = **统一 Schema 的数组**，即 `List[ProductRecord]`。
- 持久化格式：JSON 数组，或按站点/日期分文件（如 `output/<site_id>_<date>.json`），由配置或 run.py 参数决定。
