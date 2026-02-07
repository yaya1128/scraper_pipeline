# -*- coding: utf-8 -*-
"""
Lululemon: list_parser + detail_parser，逻辑来自 lululemon_data.py（防反爬与详情解析）。
"""
import json
import re
from typing import Any, Dict, List, Optional

from bs4 import BeautifulSoup

from sites.base import extract_int_price


def list_parser(raw: BeautifulSoup, config: dict) -> List[Dict[str, Any]]:
    """从列表页 soup 解析商品列表；至少含 product_name, product_link, brand。"""
    products = []
    list_cfg = config.get("list") or {}
    selectors = list_cfg.get("selectors") or {}
    product_container = selectors.get("product_container", "div.product-tile")
    name_sel = selectors.get("name", "h3.product-tile__product-name")
    link_sel = selectors.get("link", "a.link")
    price_sel = selectors.get("price", "span.price")
    base_url = config.get("base_url", "https://shop.lululemon.com")

    product_tiles = raw.find_all("div", class_="product-tile")
    if not product_tiles:
        return []

    for product in product_tiles:
        try:
            name_tag = product.find("h3", class_="product-tile__product-name")
            product_name = name_tag.get_text(strip=True) if name_tag else None
            link_tag = product.find("a", class_="link")
            href = link_tag.get("href") if link_tag else None
            product_link = f"{base_url.rstrip('/')}{href}" if href and not href.startswith("http") else (href or None)

            sale_price, regular_price = None, None
            price_container = product.find("span", class_="price")
            if price_container:
                price_text = price_container.get_text(strip=True)
                if "Sale Price" in price_text:
                    parts = price_text.split("Regular Price")
                    sale_price = parts[0].replace("Sale Price", "").strip()
                    regular_price = parts[1].strip() if len(parts) > 1 else None
                elif "Regular Price" in price_text:
                    regular_price = price_text.replace("Regular Price", "").strip()
            sale_price = extract_int_price(sale_price)
            regular_price = extract_int_price(regular_price)

            color_count_tag = product.find("p", class_="product-tile__color-count")
            color_count = color_count_tag.get_text(strip=True) if color_count_tag else None
            attributes_tag = product.find("a", class_="link")
            attributes_json = attributes_tag.get("data-lulu-attributes") if attributes_tag else None
            attributes = json.loads(attributes_json) if attributes_json else {}
            product_id = (attributes.get("product") or {}).get("productID")
            category = None
            if product_link:
                match = re.search(r"/p/([^/]+)/", product_link)
                if match:
                    category = match.group(1)

            products.append({
                "product_name": product_name,
                "product_link": product_link,
                "sale_price": sale_price,
                "regular_price": regular_price,
                "color_count": color_count,
                "productID": product_id,
                "category": category,
                "brand": config.get("brand", "lululemon"),
            })
        except Exception as e:
            print(f"[lululemon] list item parse error: {e}")
            continue
    return products


def _extract_json_ld(soup: BeautifulSoup) -> Optional[Dict[str, Any]]:
    script_tag = soup.find("script", type="application/ld+json")
    if not script_tag or not script_tag.string:
        return None
    try:
        return json.loads(script_tag.string)
    except json.JSONDecodeError:
        return None


def _extract_colors_from_detail(soup: BeautifulSoup) -> Optional[List[str]]:
    container = soup.find(attrs={"data-testid": "button-tile-group_group"})
    if not container:
        container = soup.find(attrs={"role": "radiogroup", "aria-label": re.compile(r"select\s*colou?r", re.I)})
    if not container:
        return None
    tiles = container.find_all(attrs={"data-testid": "button-tile"})
    if not tiles:
        tiles = container.find_all(attrs={"role": "radio"})
    if not tiles:
        return None
    colors = []
    for tile in tiles:
        name = tile.get("aria-label")
        if name and name.strip():
            colors.append(name.strip())
    return colors if colors else None


def _extract_sale_price_product_description(html_content: str, json_ld_data: Dict[str, Any]) -> tuple:
    sku = (json_ld_data or {}).get("sku") or ""
    match = re.search(r'"whyWeMadeThisAttributes":\{.*?"text":"(.*?)".*?\}', html_content)
    product_description = match.group(1) if match else None
    match = re.search(rf'"id":\s*"{re.escape(sku)}".*?}}', html_content) if sku else None
    list_price, sale_price = None, None
    if match:
        prices = re.search(r'"list-price":"(?P<list_price>[\d.]+)".*?"sale-price":"(?P<sale_price>[\d.]+)"', match.group(0))
        if prices:
            list_price = prices.group("list_price")
            sale_price = prices.group("sale_price")
    return list_price, sale_price, product_description


def detail_parser(raw: BeautifulSoup, config: dict) -> Dict[str, Any]:
    """从详情页 soup 解析补充字段（description, image, colors, rating 等）。"""
    if not raw:
        return {}
    try:
        html_content = str(raw)
        json_ld_data = _extract_json_ld(raw)
        if not json_ld_data:
            return {}
        list_price, sale_price, product_description = _extract_sale_price_product_description(html_content, json_ld_data)
        rating_value = (json_ld_data.get("aggregateRating") or {}).get("ratingValue")
        rating = float(rating_value) if rating_value and rating_value != "null" else None
        rating_n = (json_ld_data.get("aggregateRating") or {}).get("reviewCount")
        image = json_ld_data.get("image")
        colors_list = _extract_colors_from_detail(raw)
        return {
            "product_description": product_description,
            "sale_price": float(sale_price) if sale_price else None,
            "regular_price": float(list_price) if list_price else None,
            "image_url": image,
            "rating": rating,
            "rating_n": rating_n,
            "color_count": colors_list if isinstance(colors_list, list) else None,
            "color_count_number": len(colors_list) if colors_list else None,
        }
    except Exception as e:
        print(f"[lululemon] detail_parser error: {e}")
        return {}
