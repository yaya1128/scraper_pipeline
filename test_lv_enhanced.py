#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增强版 LV 列表页验证：使用与 pipeline 一致的 stealth（隐藏 webdriver、Google Referer、
非无头、平滑滚动）。用于确认「反检测」后能否拿到商品。
运行: python3 test_lv_enhanced.py
可选: 不按回车会在大约 30 秒后自动关闭（或等商品出现后 5 秒关闭）。
"""
import asyncio
import random
import sys
import os

# 项目根目录
_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _ROOT)


STEALTH_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
STEALTH_INIT_SCRIPT = """
    Object.defineProperty(navigator, 'webdriver', { get: () => undefined, configurable: true });
    Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5], configurable: true });
    Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'], configurable: true });
    window.chrome = { runtime: {}, loadTimes: function() {}, csi: function() {}, app: {} };
"""


async def test_enhanced_lv():
    from playwright.async_api import async_playwright

    url = "https://my.louisvuitton.com/eng-my/women/lv-mirage/_/N-tnit7hz"
    selector = "li.lv-product-list__item"

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=False,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--disable-http2",
            ],
        )
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            locale="en-US",
            user_agent=STEALTH_UA,
            extra_http_headers={
                "Accept-Language": "en-US,en;q=0.9",
                "Referer": "https://www.google.com/",
            },
        )
        await context.add_init_script(STEALTH_INIT_SCRIPT)
        page = await context.new_page()
        await page.set_extra_http_headers({"Referer": "https://www.google.com/"})

        print(f"[test_lv_enhanced] 访问: {url}")
        await page.goto(url, wait_until="networkidle", timeout=60000)
        await page.wait_for_timeout(5000)

        content = await page.content()
        if "access denied" in content.lower():
            print("[test_lv_enhanced] 仍被拒绝 (Access denied)")
            out = os.path.join(_ROOT, "output")
            os.makedirs(out, exist_ok=True)
            await page.screenshot(path=os.path.join(out, "test_denied.png"))
            print("已截图: output/test_denied.png")
            await browser.close()
            return False

        print("[test_lv_enhanced] 页面加载成功，开始平滑滚动…")
        found = False
        for i in range(4):
            await page.evaluate(
                "window.scrollBy({ top: window.innerHeight, behavior: 'smooth' })"
            )
            delay = random.randint(2000, 3500)
            await page.wait_for_timeout(delay)
            items = await page.query_selector_all(selector)
            print(f"  滚动 {i+1}/4: 找到 {len(items)} 个商品")
            if len(items) > 0:
                found = True
                first = items[0]
                name_el = await first.query_selector(".lv-product-card__name a")
                if name_el:
                    name_text = await name_el.text_content()
                    print(f"[test_lv_enhanced] 成功: {name_text.strip()}")
                break
        if not found:
            print("[test_lv_enhanced] 未找到商品元素")

        await page.wait_for_timeout(2000)
        print("\n5 秒后关闭浏览器…")
        await asyncio.sleep(5)
        await browser.close()
        return found


def main():
    ok = asyncio.run(test_enhanced_lv())
    if ok:
        print("\n结论: 增强伪装有效，可继续用 pipeline 跑 LV（已开 stealth + headless:false）")
    else:
        print("\n结论: 仍被拒，可尝试 use_chrome: true（需已安装 Chrome）或换网络/代理")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
