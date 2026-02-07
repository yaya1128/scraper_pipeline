# -*- coding: utf-8 -*-
"""共用工具：价格解析、安全取值、通用列表解析。"""
import re
from typing import Any, Dict, List, Optional

from bs4 import BeautifulSoup


def extract_int_price(price_range: Optional[str]) -> Optional[int]:
    """从价格字符串提取整数（如 '$99' -> 99, 'RM 13,970' -> 13970）。无匹配时返回 None。"""
    if not price_range or not isinstance(price_range, str):
        return None
    s = price_range.strip()
    # 去掉千位分隔符，支持 RM 13,970 / $1,299 等格式
    s = s.replace(",", "")
    # 支持 $99 / RM 13970 / 99 / 99.00
    match = re.search(r"[\$€£]?\s*(?:RM|USD|EUR|MYR)?\s*(\d+)(?:\.\d+)?", s, re.I)
    if match:
        return int(match.group(1))
    return None


def extract_currency(price_range: Optional[str]) -> Optional[str]:
    """从价格字符串提取货币代码（如 'RM 13,970' -> 'RM'）。"""
    if not price_range or not isinstance(price_range, str):
        return None
    s = price_range.strip()
    m = re.search(r"\b(RM|USD|EUR|MYR|GBP|CNY)\b", s, re.I)
    return m.group(1).upper() if m else None


def safe_get(obj: Any, *keys: str, default: Any = None) -> Any:
    """链式取 dict 键，任一层缺失则返回 default。"""
    for key in keys:
        if obj is None or not isinstance(obj, dict):
            return default
        obj = obj.get(key)
    return obj if obj is not None else default


# 通用列表容器选择器（无配置时兜底）
DEFAULT_PRODUCT_CONTAINERS = [
    "[data-product-id]",
    ".product-card",
    ".product-tile",
    ".product-item",
    "article[data-product]",
    "[data-testid*='product']",
    ".product",
]


def parse_list_generic(soup: BeautifulSoup, config: dict) -> List[Dict[str, Any]]:
    """
    通用列表解析：按 config.list.selectors 取商品容器、链接、名称、价格；
    无配置时用常见 class/属性兜底，保证至少 product_name、product_link、brand。
    """
    list_cfg = config.get("list") or {}
    selectors = list_cfg.get("selectors") or {}
    base_url = (config.get("base_url") or "").rstrip("/")
    brand = config.get("brand", "")

    product_sel = selectors.get("product_container")
    if not product_sel:
        for sel in DEFAULT_PRODUCT_CONTAINERS:
            els = soup.select(sel)
            if els:
                product_sel = sel
                break
        if not product_sel:
            product_sel = "div[class*='product'], a[href*='/p/']"
    link_sel = selectors.get("link", "a[href]")
    name_sel = selectors.get("name", "h2, h3, .product-name, [class*='name']")
    price_sel = selectors.get("price", "[class*='price'], [data-price]")

    product_attrs = list_cfg.get("product_attributes") or {}
    extract_id_attr = product_attrs.get("extract_id_from")
    id_pattern = product_attrs.get("id_pattern")

    items: List[Dict[str, Any]] = []
    containers = soup.select(product_sel) if product_sel else []
    for node in containers:
        try:
            link_el = node.select_one(link_sel) if link_sel else node.find("a", href=True)
            href = link_el.get("href") if link_el else None
            if not href:
                continue
            # 过滤掉「筛选/排序」等非商品链接（如 Balenciaga 的 searchajax?prefn1=...）
            if "searchajax" in href or "prefn" in href:
                continue
            if href.startswith("/"):
                product_link = f"{base_url}{href}" if base_url else href
            else:
                product_link = href

            name_el = node.select_one(name_sel) if name_sel else (node.find("h2") or node.find("h3"))
            product_name = (name_el.get_text(strip=True) if name_el else None) or "(no name)"

            price_el = node.select_one(price_sel) if price_sel else None
            price_text = price_el.get_text(strip=True) if price_el else None
            sale_price = extract_int_price(price_text) if price_text else None
            currency = extract_currency(price_text) if price_text else None

            product_id = None
            if extract_id_attr and id_pattern:
                attr_value = node.get(extract_id_attr) if hasattr(node, "get") else None
                if isinstance(attr_value, str):
                    match = re.search(id_pattern, attr_value)
                    if match:
                        product_id = match.group(1)

            items.append({
                "product_name": product_name,
                "product_link": product_link,
                "sale_price": sale_price,
                "regular_price": sale_price if sale_price is not None else None,
                "currency": currency,
                "brand": brand,
                "product_id": product_id,
                "category": None,
            })
        except Exception:
            continue
    return items
