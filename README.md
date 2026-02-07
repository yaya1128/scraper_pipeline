# Multi-site Scraper Pipeline

通用 Pipeline + 配置 + 每站一组 API 函数（解析/可选请求），通过注册表接入。支持 Lululemon（含防反爬与详情解析）及 8 个奢侈品站列表抓取。

## 结构

- **run.py**：唯一入口，`--url` 或 `--site` 调用 Pipeline
- **core/pipeline.py**：通用 10 步流程
- **core/fetch.py**：Playwright 列表/详情请求（防反爬：同一 context、Referer、滚动、随机延时）
- **core/normalize.py**：列表+详情 → 统一 Schema
- **registry.py**：URL → site_id，site_id → config + list_parser / detail_parser
- **config/sites/*.json**：每站配置
- **sites/*.py**：每站 list_parser、detail_parser（Lululemon 含详情解析与颜色提取）

## 用法

```bash
# 安装依赖
pip install -r requirements.txt
python -m playwright install chromium

# 按 URL 抓取（自动解析 site_id）
python run.py --url "https://shop.lululemon.com/c/women-we-made-too-much/n16o10z8mhd"

# 按 site_id 抓取（使用配置中的 list.url）
python run.py --site lululemon
python run.py --site chanel --no-detail

# 指定输出目录
python run.py --site lululemon --output-dir ./output

# 方案 1B：保存最小可复现样本到 debug_html/<site_id>/（不存整页 HTML）
python run.py --site louisvuitton --no-detail --debug
python check_sites.py --debug
```

**`--debug` 时写入内容**（精准、必要、不冗余）：
- `debug_html/<site_id>/meta.json`：url、timestamp、selectors、products_count、status（< 10KB）
- `debug_html/<site_id>/overview.png`：全页截图
- `debug_html/<site_id>/single_product.png`：商品区域截图（若选择器匹配到）
- `debug_html/<site_id>/minimal.html`：含 debug-info + 前 2 个商品 HTML 片段（截断 2000 字符），便于手动测选择器

## 怎么看 9 站爬虫效果

**1. 一键跑 9 站（仅列表、不拉详情，较快）**

```bash
cd scraper_pipeline
python check_sites.py
```

会依次跑 lululemon、louisvuitton、chanel、dior、gucci、prada、ysl、balenciaga、fendi、miumiu，最后打印**汇总**：每站商品数量 + 输出文件路径。

**2. 只看某一站**

```bash
python check_sites.py --site chanel
python check_sites.py --site lululemon --with-detail   # Lululemon 拉详情（较慢）
```

**3. 看具体数据**

- 输出目录：`scraper_pipeline/output/`
- 文件：`<site_id>_<日期>.json`，如 `lululemon_2026-02-01.json`
- 打开 JSON，结构为 `{ "products": [ {...}, ... ], "swatches": [] }`，每条商品有 `product_name`、`product_link`、`sale_price`、`brand` 等

**4. 用 run.py 单站细调**

```bash
python run.py --site lululemon                    # 列表 + 详情，写 output/
python run.py --site chanel --no-detail           # 仅列表
python run.py --site lululemon --output-dir ./out  # 指定输出目录
```

跑完后在终端看 `Done: N products` 和 `[pipeline] saved N products to ...`，再到对应 JSON 里看条数和字段即可判断效果。

## 站点

| site_id      | 说明 | 详情页 |
|-------------|------|--------|
| lululemon   | 列表+详情（Playwright 防反爬、颜色/价格/评分） | 是 |
| louisvuitton, chanel, dior, gucci, prada, ysl, balenciaga, fendi, miumiu | 列表（通用选择器兜底） | 否 |

新增站点：在 `config/sites/<site_id>.json` 写配置，在 `sites/<site_id>.py` 实现 `list_parser`（及可选 `detail_parser`），在 `registry.py` 的 `HOST_TO_SITE` 中增加 host → site_id 映射。
# scraper_pipeline
