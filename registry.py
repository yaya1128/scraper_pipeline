# -*- coding: utf-8 -*-
"""
注册表：URL → site_id，site_id → 配置 + 函数引用。
Pipeline 只通过本模块获取当前站点的 config 与 parsers，不写站点分支。
"""
import json
import os
from typing import Any, Callable, Dict, Optional

from sites.parsers import get_parsers as _get_parsers_from_sites

# 项目根目录（registry.py 所在目录）
_ROOT = os.path.dirname(os.path.abspath(__file__))
_CONFIG_SITES_DIR = os.path.join(_ROOT, "config", "sites")

# URL host → site_id（去掉 www. 后匹配）
HOST_TO_SITE: Dict[str, str] = {
    "shop.lululemon.com": "lululemon",
    "my.louisvuitton.com": "louisvuitton",
    "www.louisvuitton.com": "louisvuitton",
    "chanel.com": "chanel",
    "www.chanel.com": "chanel",
    "dior.com": "dior",
    "www.dior.com": "dior",
    "gucci.com": "gucci",
    "www.gucci.com": "gucci",
    "prada.com": "prada",
    "www.prada.com": "prada",
    "ysl.com": "ysl",
    "www.ysl.com": "ysl",
    "balenciaga.com": "balenciaga",
    "www.balenciaga.com": "balenciaga",
    "fendi.com": "fendi",
    "www.fendi.com": "fendi",
    "miumiu.com": "miumiu",
    "www.miumiu.com": "miumiu",
}


def get_site_id_from_url(url: str) -> Optional[str]:
    """从 URL 解析 site_id；无法识别时返回 None。"""
    if not url or not url.strip():
        return None
    try:
        from urllib.parse import urlparse
        parsed = urlparse(url)
        host = (parsed.netloc or "").lower()
        if not host:
            return None
        if host in HOST_TO_SITE:
            return HOST_TO_SITE[host]
        # 去掉 www. 再试
        key = host[4:] if host.startswith("www.") else host
        return HOST_TO_SITE.get(key)
    except Exception:
        return None


def get_config(site_id: str) -> dict:
    """加载该站配置；文件不存在时返回空 dict 并打印警告。"""
    path = os.path.join(_CONFIG_SITES_DIR, f"{site_id}.json")
    if not os.path.isfile(path):
        print(f"[registry] config not found: {path}")
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"[registry] config load error {path}: {e}")
        return {}


def get_parsers(site_id: str) -> Dict[str, Optional[Callable]]:
    """
    返回该站的 list_parser、detail_fetcher、detail_parser、normalize。
    若某站未注册可选函数，对应键为 None。
    """
    try:
        return _get_parsers_from_sites(site_id)
    except Exception as e:
        print(f"[registry] parsers load error for site_id={site_id}: {e}")
        raise
