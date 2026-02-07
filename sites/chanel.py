# -*- coding: utf-8 -*-
"""
Chanel: list_parser + detail_parser。详情页提取 collection（描述）、category、Material、颜色、价格、主图。
支持 list.product_urls：直接使用预置的商品 URL 列表，跳过列表页解析。
"""
import re
from typing import Any, Dict, List, Optional

from bs4 import BeautifulSoup

from .base import extract_int_price, extract_currency, parse_list_generic


def _extract_product_id_from_url(url: str) -> Optional[str]:
    """从 Chanel 商品 URL 提取 product_id，如 /p/P81222V73640U6375/ -> P81222V73640U6375"""
    if not url:
        return None
    m = re.search(r"/p/([^/]+)/", url)
    return m.group(1) if m else None


def list_parser(raw: BeautifulSoup, config: dict) -> List[Dict[str, Any]]:
    list_cfg = config.get("list") or {}
    product_urls = list_cfg.get("product_urls")
    if product_urls and isinstance(product_urls, list):
        brand = config.get("brand", "chanel")
        items = []
        seen = set()
        for url in product_urls:
            url = (url or "").strip()
            if not url or url in seen:
                continue
            seen.add(url)
            product_id = _extract_product_id_from_url(url)
            items.append({
                "product_link": url,
                "product_id": product_id,
                "product_name": "",
                "brand": brand,
            })
        return items
    return parse_list_generic(raw, config)


def detail_parser(soup: BeautifulSoup, config: dict) -> Dict[str, Any]:
    """
    从 Chanel 详情页提取：product_description、category、Material、color_list、价格、主图。
    选择器基于 data-test / data-testid 等稳定属性。
    """
    out: Dict[str, Any] = {}

    # product_description: [data-test="strHeroSplittedCollectionName"]
    desc_el = soup.select_one('[data-test="strHeroSplittedCollectionName"]')
    if desc_el:
        desc = desc_el.get_text(strip=True)
        if desc:
            out["product_description"] = desc

    # category: [data-test="strHeroSplittedProductName"]
    cat_el = soup.select_one('[data-test="strHeroSplittedProductName"]')
    if cat_el:
        cat = cat_el.get_text(strip=True)
        if cat:
            out["category"] = cat

    # Material + color: [data-testid="strProductDetails"] -> "Tweed<br>Pink, Purple, White & Gold"
    details_el = soup.select_one('[data-testid="strProductDetails"]')
    if details_el:
        for br in details_el.find_all("br"):
            br.replace_with("|||")
        text = details_el.get_text(strip=True)
        parts = [p.strip() for p in text.split("|||") if p.strip()]
        if len(parts) >= 1 and parts[0]:
            out["attributes"] = [{"name": "Material", "value": parts[0]}]
        if len(parts) >= 2 and parts[1]:
            # 按逗号分割，不拆分 "White & Gold"
            colors = [c.strip() for c in parts[1].split(",") if c.strip()]
            out["color_list"] = colors
            out["color_count"] = len(colors)

    # 价格: #hero-splitted-price-product 或 [data-test="strHeroSplittedProductPrice"]
    price_el = soup.select_one("#hero-splitted-price-product") or soup.select_one(
        '[data-test="strHeroSplittedProductPrice"] span'
    )
    if price_el:
        price_text = price_el.get_text(strip=True)
        out["sale_price"] = extract_int_price(price_text)
        out["currency"] = extract_currency(price_text)
        out["regular_price"] = out["sale_price"]

    # image_url: .cc-hero-splitted__img-wrapper img 或 .cc-hero-splitted__img-low
    img_el = (
        soup.select_one(".cc-hero-splitted__img-wrapper img")
        or soup.select_one(".cc-hero-splitted__img-low")
    )
    if img_el and img_el.get("src"):
        out["image_url"] = img_el["src"].strip()

    return out


def normalize(item: Dict[str, Any]) -> Dict[str, Any]:
    """
    Chanel 专用归一化：regular_price 非 null 时与 sale_price 相同；
    移除 Chanel 不提供的 rating、rating_count、raw。
    """
    from core.normalize import default_normalize  # type: ignore[import-untyped]

    rec = default_normalize(item)

    if rec.get("regular_price") is None and rec.get("sale_price") is not None:
        rec["regular_price"] = rec["sale_price"]

    # Chanel 无评分/评价，移除
    for key in ("rating", "rating_count", "raw"):
        rec.pop(key, None)

    return rec
