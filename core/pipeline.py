# -*- coding: utf-8 -*-
"""
通用 Pipeline 主流程：URL/site_id → 加载配置与解析器 → 拉列表 → 解析列表 → 拉详情（可选）→ 解析详情 → 归一化 → 输出。
不写站点 if/else，全部通过 registry 获取 config 与 parsers。
"""
import asyncio
import os
from typing import Any, Dict, List, Optional

from bs4 import BeautifulSoup

from core import fetch as fetch_module
from core.normalize import default_normalize
from registry import get_config, get_parsers, get_site_id_from_url


async def run(
    url: Optional[str] = None,
    site_id: Optional[str] = None,
    opts: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """
    执行单站抓取。
    :param url: 列表页 URL；若与 site_id 同时提供，以 url 为准用于拉列表。
    :param site_id: 站点 ID；若不提供则从 url 解析。
    :param opts: 可选，如 output_dir、max_pages、fetch_detail 覆盖等。
    :return: 统一 Schema 的商品列表。
    """
    opts = opts or {}
    if site_id is None and url:
        site_id = get_site_id_from_url(url)
    if not site_id:
        raise ValueError("need url or site_id to resolve site")
    config = get_config(site_id)
    if not config:
        raise ValueError(f"config not found for site_id={site_id}")
    parsers = get_parsers(site_id)
    list_parser = parsers["list_parser"]
    detail_fetcher = parsers.get("detail_fetcher")
    detail_parser = parsers.get("detail_parser")
    normalize_fn = parsers.get("normalize")

    list_cfg = config.get("list") or {}
    detail_cfg = config.get("detail") or {}
    fetch_detail = opts.get("fetch_detail")
    if fetch_detail is None:
        fetch_detail = detail_cfg.get("fetch", True)
    link_from_list = detail_cfg.get("link_from_list", "product_link")

    # 列表 URL
    list_url = url or list_cfg.get("url") or (list_cfg.get("url_tpl") or "").format(page=1)

    context, browser = await fetch_module.create_browser_context(config)
    debug_opts = dict(opts) if opts else {}
    debug_opts["site_id"] = site_id
    try:
        list_html = await fetch_module.get_list_page(context, list_url, config, opts=debug_opts)
    except Exception as e:
        print(f"[pipeline] get_list_page failed: {e}")
        await browser.close()
        return []

    soup = BeautifulSoup(list_html, "html.parser")
    try:
        items = list_parser(soup, config)
    except Exception as e:
        print(f"[pipeline] list_parser failed: {e}")
        items = []

    if not items:
        await browser.close()
        return []

    brand = config.get("brand", site_id)
    for item in items:
        if item.get("brand") is None:
            item["brand"] = brand

    if fetch_detail and detail_parser:
        for i, item in enumerate(items):
            link = item.get(link_from_list) or item.get("product_link")
            if not link:
                continue
            fetch_module._throttle(config)
            raw_html = None
            if detail_fetcher:
                try:
                    raw_html = detail_fetcher(link, {"context": context, "config": config})
                    if asyncio.iscoroutine(raw_html):
                        raw_html = await raw_html
                except Exception as e:
                    print(f"[pipeline] detail_fetcher failed for {link[:50]}...: {e}")
            else:
                raw_html = await fetch_module.fetch_detail_page(context, link, config)
            if raw_html:
                try:
                    detail_soup = BeautifulSoup(raw_html, "html.parser")
                    detail_data = detail_parser(detail_soup, config)
                    if detail_data:
                        for k, v in detail_data.items():
                            if v is not None:
                                item[k] = v
                except Exception as e:
                    print(f"[pipeline] detail_parser failed for item {i}: {e}")

    normalized = []
    for item in items:
        if normalize_fn:
            rec = normalize_fn(item)
        else:
            rec = default_normalize(item)
        normalized.append(rec)

    await browser.close()

    output_dir = opts.get("output_dir")
    if output_dir:
        _save_output(site_id, normalized, output_dir, opts)
    return normalized


def _save_output(site_id: str, products: List[Dict], output_dir: str, opts: Dict) -> None:
    import json
    from datetime import datetime

    # 去掉值为 None 的字段，使输出更干净
    def drop_none(d: dict) -> dict:
        return {k: v for k, v in d.items() if v is not None}

    cleaned = [drop_none(p) for p in products]
    os.makedirs(output_dir, exist_ok=True)
    current_date = datetime.now().strftime("%Y-%m-%d")
    filename = opts.get("output_filename") or f"{site_id}_{current_date}.json"
    path = os.path.join(output_dir, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"products": cleaned, "swatches": []}, f, ensure_ascii=False, indent=2)
    print(f"[pipeline] saved {len(products)} products to {path}")
