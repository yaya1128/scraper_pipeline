# -*- coding: utf-8 -*-
"""
方案 1B：最小可复现样本。只保存必要且足够的内容，不存整页 HTML。
输出：debug_html/<site_id>/meta.json、overview.png、single_product.png、minimal.html
"""
import os
import re
from datetime import datetime
from typing import Any, Dict, Optional


async def save_minimal_sample(page: Any, config: dict) -> Optional[str]:
    """
    在列表页 page 关闭前调用：保存元数据、全页截图、商品区域截图、精简 HTML 片段。
    返回 debug 目录路径；失败返回 None。
    """
    site_id = config.get("site_id") or "unknown"
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    debug_dir = os.path.join(root, "debug_html", site_id)
    try:
        os.makedirs(debug_dir, exist_ok=True)
    except Exception as e:
        print(f"[debug_capture] mkdir failed: {e}")
        return None

    list_cfg = config.get("list") or {}
    selectors = list_cfg.get("selectors") or {}
    # 兼容 product_container 与 products
    product_selector = selectors.get("product_container") or selectors.get("products") or "body"

    sample: Dict[str, Any] = {
        "url": page.url,
        "timestamp": datetime.now().isoformat(),
        "selectors": selectors,
        "product_selector_used": product_selector,
        "products_count": 0,
        "status": "unknown",
        "error": None,
    }

    # 1. 全页截图（必存）
    try:
        await page.screenshot(path=os.path.join(debug_dir, "overview.png"), full_page=True)
    except Exception as e:
        sample["error"] = str(e)
        sample["status"] = "screenshot_failed"

    # 2. 商品区域截图（若有选择器且能匹配到）
    try:
        el = await page.query_selector(product_selector)
        if el:
            await el.screenshot(path=os.path.join(debug_dir, "single_product.png"))
    except Exception:
        pass

    # 3. 统计商品数 + 取前 2 个商品的 inner_html 做片段（清理 script/style、压缩空白、截断 2000 字符）
    html_snippets: list = []
    try:
        products = await page.query_selector_all(product_selector)
        sample["products_count"] = len(products)
        sample["status"] = "success" if products else "no_products"
        for i, product in enumerate(products[:2]):
            outer = await product.inner_html()
            cleaned = re.sub(r"<script[^>]*>.*?</script>", "", outer, flags=re.DOTALL | re.IGNORECASE)
            cleaned = re.sub(r"<style[^>]*>.*?</style>", "", cleaned, flags=re.DOTALL | re.IGNORECASE)
            cleaned = re.sub(r"\s+", " ", cleaned).strip()
            html_snippets.append(f"<!-- 商品 {i + 1} -->\n{cleaned[:2000]}")
    except Exception as e:
        sample["error"] = str(e)
        sample["status"] = "parse_failed"

    html_snippet = "\n\n".join(html_snippets) if html_snippets else ""

    # 4. 保存 meta.json（必存，不含 html 片段以控制 < 10KB）
    import json
    meta = {k: v for k, v in sample.items() if k != "html_snippet"}
    meta_path = os.path.join(debug_dir, "meta.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)

    # 5. 保存 minimal.html（含 debug-info + 商品片段，便于手动测选择器）
    minimal_path = os.path.join(debug_dir, "minimal.html")
    with open(minimal_path, "w", encoding="utf-8") as f:
        f.write(
            f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Debug: {site_id}</title>
    <style>
        body {{ font-family: sans-serif; margin: 20px; }}
        .debug-info {{ background: #f5f5f5; padding: 15px; margin-bottom: 20px; }}
    </style>
</head>
<body>
    <div class="debug-info">
        <h3>网站: {site_id}</h3>
        <p>URL: {sample['url']}</p>
        <p>时间: {sample['timestamp']}</p>
        <p>商品选择器: {product_selector}</p>
        <p>找到商品数: {sample['products_count']}</p>
        <p>状态: {sample['status']}</p>
    </div>
    <hr>
    <div id="products-container">
{html_snippet or '（无商品片段）'}
    </div>
</body>
</html>
"""
        )

    print(f"[debug_capture] saved minimal sample to {debug_dir}")
    return debug_dir
