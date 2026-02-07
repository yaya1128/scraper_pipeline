# -*- coding: utf-8 -*-
"""Balenciaga 列表解析：先走通用选择器，若无结果则用「所有 .html 商品链接」兜底。"""
import re
from bs4 import BeautifulSoup
from sites.base import parse_list_generic, extract_int_price, extract_currency


def _parse_by_product_links(soup: BeautifulSoup, config: dict):
    """
    兜底：收集所有指向商品详情页的 a[href*='.html']，排除 searchajax/筛选链接，
    用链接文本或邻近 h2/h3 作为名称，父节点内价格文本解析价格。
    """
    list_cfg = config.get("list") or {}
    base_url = (config.get("base_url") or "").rstrip("/")
    brand = config.get("brand", "balenciaga")
    domain = "balenciaga.com"

    items = []
    for a in soup.select("a[href*='.html']"):
        href = a.get("href") or ""
        if "searchajax" in href or "prefn" in href:
            continue
        if domain not in href and not href.startswith("/"):
            continue
        if href.startswith("/"):
            product_link = f"{base_url}{href}" if base_url else href
        else:
            product_link = href

        # 名称：链接文本或同容器内 h2/h3
        name = a.get_text(strip=True) or "(no name)"
        parent = a.parent
        for _ in range(5):
            if not parent:
                break
            h = parent.find(["h2", "h3"])
            if h and h.get_text(strip=True):
                name = h.get_text(strip=True)
                break
            parent = getattr(parent, "parent", None)

        # 价格：优先用 schema.org [itemprop="price"]（content 或文本），否则用父级内价格文本
        sale_price = None
        currency = None
        node = a.parent
        for _ in range(8):
            if not node:
                break
            price_el = node.find(attrs={"itemprop": "price"})
            if price_el:
                # content="15200.00" 或文本 "RM 15,200"
                content_val = price_el.get("content")
                if content_val:
                    try:
                        sale_price = int(float(content_val))
                    except (ValueError, TypeError):
                        sale_price = extract_int_price(content_val)
                if sale_price is None:
                    sale_price = extract_int_price(price_el.get_text(strip=True))
                curr_el = node.find(attrs={"itemprop": "priceCurrency"})
                if curr_el:
                    currency = (curr_el.get("content") or curr_el.get_text(strip=True) or "").upper() or None
                if currency is None and node:
                    currency = extract_currency(price_el.get_text(strip=True))
                break
            node = getattr(node, "parent", None)
        if sale_price is None:
            price_text = None
            node = a.parent
            for _ in range(5):
                if not node:
                    break
                txt = node.get_text(separator=" ", strip=True)
                if re.search(r"RM\s*[\d,]+|€\s*[\d,]+|\$\s*[\d,]+", txt):
                    price_text = txt
                    break
                node = getattr(node, "parent", None)
            sale_price = extract_int_price(price_text) if price_text else None
            currency = extract_currency(price_text) if price_text else currency

        items.append({
            "product_name": name,
            "product_link": product_link,
            "sale_price": sale_price,
            "regular_price": sale_price,
            "currency": currency,
            "brand": brand,
            "product_id": None,
            "category": None,
        })
    # 按 product_link 去重，保留首次出现
    seen = set()
    unique = []
    for it in items:
        link = it.get("product_link")
        if link and link not in seen:
            seen.add(link)
            unique.append(it)
    return unique


def list_parser(raw: BeautifulSoup, config: dict):
    items = parse_list_generic(raw, config)
    if not items:
        items = _parse_by_product_links(raw, config)
    return items


def detail_parser(raw: BeautifulSoup, config: dict):
    """
    详情页解析：
    - product_name: h1.c-product__name / [itemprop="name"]
    - product_description: p.c-product__longdesc
    - image_url: img.c-product__image / [itemprop="image"] 的 src 或 data-src
    - category: 面包屑 .c-breadcrumbs__link span[itemprop="name"]（如 Coats & Jackets）
    - product_id: 图片 data-url 中的 pid= 或 URL 末尾款号
    - sale_price / currency: [itemprop="price"]、[itemprop="priceCurrency"]
    """
    out = {}
    # product_name: <h1 class="c-product__name" itemprop="name">
    name_el = raw.select_one("h1.c-product__name") or raw.find(attrs={"itemprop": "name"})
    if name_el:
        out["product_name"] = name_el.get_text(strip=True)
    # product_description: <p class="c-product__longdesc">
    desc_el = raw.select_one("p.c-product__longdesc")
    if desc_el:
        out["product_description"] = desc_el.get_text(strip=True)
    # image_url: img[itemprop="image"] 或 .c-product__image，优先 src 再 data-src
    img_el = raw.select_one("img.c-product__image") or raw.find("img", attrs={"itemprop": "image"})
    if img_el:
        out["image_url"] = img_el.get("src") or img_el.get("data-src") or None
    # category: 面包屑最后一层或含 itemtype 的 .c-breadcrumbs__link span[itemprop="name"]
    bread_links = raw.select(".c-breadcrumbs__link")
    for link in bread_links:
        span = link.find("span", attrs={"itemprop": "name"})
        if span and span.get_text(strip=True):
            out["category"] = span.get_text(strip=True).replace("&amp;", "&")
            break
    # product_id: 从图片按钮 data-url 的 pid= 或 URL 中款号（如 857365TTO382866）
    pid = None
    btn = raw.select_one("button[data-url*='pid=']")
    if btn:
        url_attr = btn.get("data-url") or ""
        m = re.search(r"pid=([A-Za-z0-9_-]+)", url_attr)
        if m:
            pid = m.group(1)
    if not pid and img_el:
        src = (img_el.get("src") or img_el.get("data-src") or "")
        m = re.search(r"/([A-Za-z0-9_-]+)_[A-Z]\.jpg", src)
        if m:
            pid = m.group(1)
    if pid:
        out["product_id"] = pid
    # price / currency
    price_el = raw.find(attrs={"itemprop": "price"})
    if price_el:
        content_val = price_el.get("content")
        if content_val:
            try:
                out["sale_price"] = int(float(content_val))
            except (ValueError, TypeError):
                out["sale_price"] = extract_int_price(content_val)
        if out.get("sale_price") is None:
            out["sale_price"] = extract_int_price(price_el.get_text(strip=True))
    curr_el = raw.find(attrs={"itemprop": "priceCurrency"})
    if curr_el:
        out["currency"] = (curr_el.get("content") or curr_el.get_text(strip=True) or "").upper() or None
    return out
