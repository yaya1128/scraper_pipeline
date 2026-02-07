# -*- coding: utf-8 -*-
"""
列表+详情合并结果 → 统一 Schema（见 docs/02-schema.md）。
支持 Lululemon 的 color_count（列表）/ color_count_number、rating_n → rating_count、productID → product_id。
"""
from typing import Any, Dict, List


# 统一 Schema 字段顺序与默认
SCHEMA_KEYS = [
    "product_name",
    "product_link",
    "product_description",
    "sale_price",
    "regular_price",
    "currency",
    "color_list",
    "color_count",
    "image_url",
    "product_id",
    "category",
    "brand",
    "rating",
    "rating_count",
    "attributes",
    "raw",
]


def default_normalize(item: Dict[str, Any]) -> Dict[str, Any]:
    """
    将 list_parser + detail_parser 合并后的单条 item 映射为统一 Schema。
    - color_count 若为 list 则转为 color_list，并设 color_count 为长度
    - rating_n -> rating_count
    - productID -> product_id
    - image -> image_url（若存在）
    """
    out: Dict[str, Any] = {}
    # 字段名映射（站点产出 -> Schema）
    name_map = {
        "productID": "product_id",
        "rating_n": "rating_count",
        "image": "image_url",
    }
    color_list_raw = item.get("color_count")
    if isinstance(color_list_raw, list):
        out["color_list"] = color_list_raw
        out["color_count"] = len(color_list_raw)
    else:
        out["color_list"] = item.get("color_list") if isinstance(item.get("color_list"), list) else []
        out["color_count"] = item.get("color_count_number") if "color_count_number" in item else item.get("color_count")
        if out["color_count"] is None and out["color_list"]:
            out["color_count"] = len(out["color_list"])

    for key in SCHEMA_KEYS:
        if key in out:
            continue
        if key in item:
            out[key] = item[key]
            continue
        for old_name, new_name in name_map.items():
            if new_name == key and old_name in item:
                out[key] = item[old_name]
                break
        else:
            if key == "attributes" and key not in out:
                out[key] = item.get("attributes") if isinstance(item.get("attributes"), list) else []
            elif key == "raw":
                out[key] = item.get("raw")
            elif key not in out:
                out[key] = None

    # 保证必填
    if out.get("product_name") is None:
        out["product_name"] = ""
    if out.get("product_link") is None:
        out["product_link"] = ""
    if out.get("brand") is None:
        out["brand"] = ""
    if not isinstance(out.get("attributes"), list):
        out["attributes"] = []
    return out
