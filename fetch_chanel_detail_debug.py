#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
单独抓取一条 Chanel 详情页并保存 HTML，用于排查解析为 null 的原因。
用法: python3 fetch_chanel_detail_debug.py
"""
import asyncio
import json
import os

async def main():
    from playwright.async_api import async_playwright

    with open(os.path.join(os.path.dirname(__file__), "config", "sites", "chanel.json")) as f:
        config = json.load(f)

    url = config["list"]["product_urls"][0]
    detail_cfg = config.get("detail") or {}
    timeout_ms = detail_cfg.get("timeout_ms", 30000)
    wait_ms = detail_cfg.get("wait_after_load_ms", 8000)

    print(f"Fetching: {url}")
    print(f"Wait after load: {wait_ms}ms")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
            await page.wait_for_timeout(wait_ms)
            html = await page.content()
        finally:
            await browser.close()

    out_path = os.path.join(os.path.dirname(__file__), "output", "chanel_detail_debug.html")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Saved to: {out_path}")
    print(f"HTML length: {len(html)} chars")

    # 快速检查关键选择器是否存在于 HTML 中
    for sel in ['strHeroSplittedCollectionName', 'hero-splitted-price-product', 'strProductDetails', 'cc-hero-splitted__img-low']:
        print(f"  Contains '{sel}': {sel in html}")

if __name__ == "__main__":
    asyncio.run(main())
