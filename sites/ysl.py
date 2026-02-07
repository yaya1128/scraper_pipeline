# -*- coding: utf-8 -*-
"""
YSL: list_parser + detail_parser。详情页提取颜色、完整价格、描述、主图。
"""
import re
from typing import Any, Dict, List

from bs4 import BeautifulSoup

from sites.base import extract_int_price, extract_currency, parse_list_generic


def list_parser(raw: BeautifulSoup, config: dict) -> List[Dict[str, Any]]:
    return parse_list_generic(raw, config)


def detail_parser(soup: BeautifulSoup, config: dict) -> Dict[str, Any]:
    """
    从 YSL 详情页提取：颜色、价格、货币、描述、主图。
    选择器基于用户提供的 HTML 结构，优先使用 data-qa/data-theme 等稳定属性。
    """
    out: Dict[str, Any] = {}

    # 价格：[data-qa="pdp-mobile-price-field"] -> "RM 13,970"
    price_el = soup.select_one('[data-qa="pdp-mobile-price-field"]')
    if price_el:
        price_text = price_el.get_text(strip=True)
        out["sale_price"] = extract_int_price(price_text)
        out["currency"] = extract_currency(price_text)
        out["regular_price"] = out["sale_price"]  # 无特价时与 sale_price 相同

    # 颜色：.sc-15b44914-2 p 或 .sc-4868c095-8
    color_el = soup.select_one("div.sc-15b44914-2 p") or soup.select_one("div.sc-4868c095-8")
    if color_el:
        color = color_el.get_text(strip=True)
        if color and color.lower() not in ("other colors",):
            out["color_list"] = [color]
            out["color_count"] = 1

    # 描述：div.sc-15b44914-0 下的 button.sc-15b44914-3
    desc_el = soup.select_one("div.sc-15b44914-0 button.sc-15b44914-3") or soup.select_one(
        "button[data-imt-p]"
    )
    if desc_el:
        desc = desc_el.get_text(strip=True)
        if desc:
            out["product_description"] = desc

    # 主图：div[data-theme="ysl"] 下 button.sc-53f2741a-3 img
    img_el = (
        soup.select_one('div[data-theme="ysl"] button.sc-53f2741a-3 img')
        or soup.select_one('div[data-theme="ysl"] button[type="button"] img')
    )
    if img_el and img_el.get("src"):
        out["image_url"] = img_el["src"].strip()

    return out


def _first_capitalized_word(name: str) -> str:
    """取 product_name 中第一个首字母大写的词作为 category。"""
    if not name or not isinstance(name, str):
        return ""
    words = name.split()
    for w in words:
        if w and w[0].isupper():
            return w
    return words[0] if words else ""


def normalize(item: Dict[str, Any]) -> Dict[str, Any]:
    """
    YSL 专用归一化：category=首个大写词，regular_price 非 null，移除 rating/rating_count/attributes/raw。
    """
    from core.normalize import default_normalize

    rec = default_normalize(item)

    # category = product_name 的第一个大写词
    if rec.get("product_name"):
        rec["category"] = _first_capitalized_word(rec["product_name"])

    # regular_price 不写 null，无特价时与 sale_price 相同
    if rec.get("regular_price") is None and rec.get("sale_price") is not None:
        rec["regular_price"] = rec["sale_price"]

    # YSL 不提供这些字段，移除
    for key in ("rating", "rating_count", "attributes", "raw"):
        rec.pop(key, None)

    return rec
