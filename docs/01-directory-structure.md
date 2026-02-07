# 01 - 目录与模块划分

## 1. 设计原则

- **单入口**：全站只通过一个入口（CLI 或脚本）触发，不按站点写多个可执行文件。
- **Pipeline 唯一**：列表/详情拉取与解析的流程由一套通用 Pipeline 驱动，站点差异通过「配置 + 注册表函数」解决。
- **每站一组 API**：每站只提供并注册少量函数（list_parser、可选 detail_fetcher/detail_parser），放在 `sites/` 下，不为每站单独写「主」py 文件。

---

## 2. 根目录约定

项目根目录：`scraper_pipeline/`（或你指定的项目根）。

根目录下仅包含：

- 入口脚本
- 核心模块目录
- 配置目录
- 站点实现目录
- 设计/文档目录
- 依赖与环境文件

---

## 3. 目录结构

```
scraper_pipeline/
├── run.py                    # 唯一入口：解析参数（URL 或 site_id + 参数），调用 Pipeline
├── core/                     # 通用 Pipeline 与请求层
│   ├── __init__.py
│   ├── pipeline.py           # 通用 Pipeline 主流程（10 步）
│   ├── fetch.py              # 通用「获取列表页/详情页」实现（Playwright / requests）
│   └── normalize.py         # 列表+详情 → 统一 Schema 的归一化逻辑（可选 per-site 扩展）
├── registry.py               # 注册表：URL → site_id，site_id → config + 函数引用
├── config/                   # 配置存储
│   ├── sites/                # 每站一份配置
│   │   ├── lululemon.json
│   │   ├── louisvuitton.json
│   │   ├── chanel.json
│   │   └── ...               # 其余站点
│   └── schema.json           # 可选：全局默认/约束（如超时、并发上限）
├── sites/                    # 每站一组 API 函数（解析/可选请求）
│   ├── __init__.py           # 可选：统一导出或空
│   ├── base.py               # 可选：共用工具函数（如 extract_int_price、safe_get）
│   ├── lululemon.py          # list_parser, detail_parser（+ 可选 detail_fetcher）
│   ├── louisvuitton.py
│   ├── chanel.py
│   ├── dior.py
│   ├── gucci.py
│   ├── prada.py
│   ├── ysl.py
│   ├── balenciaga.py
│   ├── fendi.py
│   └── miumiu.py
├── docs/                     # 设计文档（本目录）
│   ├── 01-directory-structure.md
│   ├── 02-schema.md
│   ├── 03-config-format.md
│   └── 04-registry-contract.md
├── output/                   # 默认输出目录（可配置到别处）
│   └── .gitkeep
├── requirements.txt
└── README.md
```

---

## 4. 模块职责一览

| 路径 | 职责 | 依赖 |
|------|------|------|
| `run.py` | 解析 CLI/参数 → 调 `core.pipeline.run(url \| site_id, opts)` | `core.pipeline`, `registry` |
| `core/pipeline.py` | 实现 10 步流程；只依赖 registry 与 config，不写站点 if/else | `core.fetch`, `registry`, `config` |
| `core/fetch.py` | 按配置用 Playwright 或 requests 拉列表/详情 HTML 或 JSON | 无站点逻辑 |
| `core/normalize.py` | 将 list_parser / detail_parser 输出映射为统一 Schema | 见 02-schema |
| `registry.py` | URL/host → site_id；site_id → 加载 config、取 list_parser / detail_fetcher / detail_parser | `config/sites/*`, `sites/*` |
| `config/sites/<site_id>.json` | 该站 list_url、分页、fetch_mode、选择器等 | 无 |
| `sites/<site_id>.py` | 实现并导出 list_parser，以及可选的 detail_fetcher、detail_parser | 仅读 config，不读其他站点 |

---

## 5. 与现有 Lululemon 脚本的关系

- 现有 `lululemon_data.py`（或 Desktop 上的单文件脚本）中的**列表解析、详情请求、详情解析**逻辑，将拆出并迁入：
  - `config/sites/lululemon.json`：URL、分页、选择器、fetch_mode 等
  - `sites/lululemon.py`：`list_parser`、`detail_parser`（及如需的 `detail_fetcher`）
- 迁入完成后，该站**只**通过 `run.py` + Pipeline + 注册表运行，不再保留独立可执行脚本（或保留为薄封装，仅调 `run.py`）。

---

## 6. 扩展性

- **新增站点**：在 `config/sites/` 增加 `<new_site>.json`，在 `sites/` 增加 `<new_site>.py` 并实现约定函数，在 `registry.py` 中注册该 site_id 与 URL 规则；**不修改** `core/pipeline.py` 和 `run.py` 的流程逻辑。
- **新增请求方式**：在 `core/fetch.py` 中增加新 fetch_mode（如 `selenium`），在配置格式中增加对应选项即可。
