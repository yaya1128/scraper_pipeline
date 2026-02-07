# -*- coding: utf-8 -*-
import re
from bs4 import BeautifulSoup
from sites.base import parse_list_generic


def list_parser(raw: BeautifulSoup, config: dict):
    return parse_list_generic(raw, config)


def detail_parser(raw: BeautifulSoup, config: dict):
    """
    Miu Miu 详情页：
    - product_name: h3 > h1 文案（如 Waxed suede leather vest）
    - attributes: 若有 "Soon available online" 文案则设为 ["Soon available online"]，否则 []
    - color_list: Color: 后的 span 文案（如 Cognac）-> ["Cognac"]
    """
    out = {}
    # product_name: h3 内的 h1（如 Waxed suede leather vest）
    h1 = raw.select_one("h3 h1")
    if h1 and h1.get_text(strip=True):
        out["product_name"] = h1.get_text(strip=True)
    # attributes: div 含 "Soon available online" 则 attributes = ["Soon available online"]
    for div in raw.select("div.mt-2, div[class*='mt-']"):
        txt = div.get_text(strip=True)
        if txt and "Soon available online" in txt:
            out["attributes"] = ["Soon available online"]
            break
    if "attributes" not in out:
        out["attributes"] = []
    # color_list: <p>Color:</p> 后 <p><span class="ml-2 ...">Cognac</span></p>
    for p in raw.select("p"):
        if re.match(r"Color\s*:?", p.get_text(strip=True) or ""):
            next_p = p.find_next_sibling("p")
            if next_p:
                span = next_p.find("span")
                if span:
                    color_val = span.get_text(strip=True)
                    if color_val:
                        out["color_list"] = [color_val]
            break
    if "color_list" not in out:
        out["color_list"] = []
    return out
