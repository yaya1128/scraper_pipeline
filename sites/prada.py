# -*- coding: utf-8 -*-
import re
from bs4 import BeautifulSoup
from sites.base import parse_list_generic


def list_parser(raw: BeautifulSoup, config: dict):
    return parse_list_generic(raw, config)


def _first_url_from_srcset(srcset: str) -> str:
    """从 srcset 取第一个 URL（逗号前或空格前）。"""
    if not srcset or not srcset.strip():
        return ""
    part = srcset.strip().split(",")[0].strip()
    return part.split()[0].strip() if part else ""


def detail_parser(raw: BeautifulSoup, config: dict):
    """
    Prada 详情页：
    - image_url: <picture> 内 <source srcset="..."> 或 <img srcset="..."> 的第一个 URL
    - color_list: Color 标签后的文案（如 Olive Green）-> ["Olive Green"]
    - attributes: 不输出，固定 []
    """
    out = {}
    # image_url: picture > source[srcset] 或 img[srcset]，取第一个可用 URL
    picture = raw.select_one("picture")
    if picture:
        for tag in picture.select("source[srcset], img[srcset]"):
            srcset = tag.get("srcset")
            if srcset:
                url = _first_url_from_srcset(srcset)
                if url and "placeholder" not in url:
                    out["image_url"] = url
                    break
        if "image_url" not in out:
            img = picture.find("img", src=True)
            if img and img.get("src") and "placeholder" not in img.get("src", ""):
                out["image_url"] = img["src"]
    # color_list: <div class="block ..."><p>Color</p><p>Olive Green</p></div>
    for p in raw.select("div p"):
        if (p.get_text(strip=True) or "").strip() == "Color":
            next_p = p.find_next_sibling("p")
            if next_p:
                color_val = next_p.get_text(strip=True)
                if color_val:
                    out["color_list"] = [color_val]
            break
    if "color_list" not in out:
        out["color_list"] = []
    out["attributes"] = []
    return out
