# -*- coding: utf-8 -*-
"""
通用请求层：按配置用 Playwright 或 requests 拉列表/详情。
复用 lululemon_data.py 的防反爬策略：同一 context、Referer、随机延时、滚动加载、落地页兜底。
"""
import os
import asyncio
import random
import time
from typing import Any, Dict, Optional

# 默认 User-Agent，与浏览器一致减少 403
DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
)
# Stealth 时使用更常见的 Mac Chrome UA，降低自动化特征
STEALTH_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

# 注入到所有新页面的脚本：隐藏 webdriver / 自动化指纹（反检测）
STEALTH_INIT_SCRIPT = """
    Object.defineProperty(navigator, 'webdriver', { get: () => undefined, configurable: true });
    Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5], configurable: true });
    Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'], configurable: true });
    window.chrome = { runtime: {}, loadTimes: function() {}, csi: function() {}, app: {} };
"""


def _throttle(config: dict) -> None:
    """根据配置做随机延时（秒）。"""
    throttle = config.get("throttle") or {}
    min_ms = throttle.get("delay_min_ms", 1000)
    max_ms = throttle.get("delay_max_ms", 3000)
    delay_sec = random.uniform(min_ms / 1000.0, max_ms / 1000.0)
    time.sleep(delay_sec)


async def _get_list_page_playwright(
    context: Any,
    url: str,
    config: dict,
    *,
    referer: Optional[str] = None,
    product_selector: Optional[str] = None,
    max_scrolls: int = 8,
    scroll_delay_ms: int = 2000,
    wait_timeout_ms: int = 20000,
    scrolls_without_new_items_limit: int = 2,
    opts: Optional[Dict[str, Any]] = None,
) -> str:
    """
    列表页：同一 context 内打开 URL，设置 Referer，等待 DOM，滚动加载，可选点击进入列表，返回 HTML。
    """
    page = await context.new_page()
    fetch_cfg = config.get("fetch") or {}
    base_url = config.get("base_url") or ""
    stealth = fetch_cfg.get("stealth", False)
    headers = {
        "referer": "https://www.google.com/" if stealth else (referer or base_url or url),
        "accept-language": "en-US,en;q=0.9",
    }
    await page.set_extra_http_headers(headers)

    wait_until = fetch_cfg.get("wait_until", "domcontentloaded")
    goto_timeout = fetch_cfg.get("goto_timeout_ms", 15000)
    await page.goto(url, wait_until=wait_until, timeout=goto_timeout)
    wait_ms = fetch_cfg.get("wait_after_load_ms", 2000)
    if wait_ms:
        await page.wait_for_timeout(wait_ms)

    # 反检测：若开启 stealth，先检查是否被拒（Access denied）
    if stealth:
        early_content = await page.content()
        if "access denied" in early_content.lower():
            print("[fetch] Access denied，站点可能识别为自动化；建议 headless=false 或换网络再试")
            try:
                out_dir = os.path.join(os.path.dirname(__file__), "..", "output")
                os.makedirs(out_dir, exist_ok=True)
                await page.screenshot(path=os.path.join(out_dir, "lv_denied.png"))
                print(f"[fetch] 已保存截图: output/lv_denied.png")
            except Exception:
                pass
            await page.close()
            return ""

    scroll_cfg = fetch_cfg.get("scroll") or {}
    enabled = scroll_cfg.get("enabled", True)
    selector = product_selector or scroll_cfg.get("wait_selector") or "body"
    smooth_scroll = stealth and scroll_cfg.get("smooth_scroll", True)

    scroll_js = (
        "window.scrollBy({ top: window.innerHeight, behavior: 'smooth' })"
        if smooth_scroll
        else "window.scrollBy(0, window.innerHeight)"
    )
    for _ in range(2):
        await page.evaluate(scroll_js)
        delay = random.randint(1500, 3000) if smooth_scroll else min(scroll_delay_ms, 1500)
        await page.wait_for_timeout(delay)

    try:
        # state="attached" 表示只要元素在 DOM 中即可，不要求可见（避免懒加载/视窗外导致超时）
        await page.wait_for_selector(selector, timeout=wait_timeout_ms, state="attached")
    except Exception as e:
        print(f"[fetch] list page may be landing page, selector not found: {e}")
        # 可选：从 config 取 fallback_click_selectors 尝试点击进入列表
        fallback = (config.get("list") or {}).get("fallback_click_selectors")
        if fallback:
            for sel in fallback:
                links = await page.query_selector_all(sel)
                for link in links:
                    try:
                        await link.click()
                        await page.wait_for_timeout(min(scroll_delay_ms + 1000, 3000))
                        await page.wait_for_selector(selector, timeout=wait_timeout_ms, state="attached")
                        break
                    except Exception:
                        continue
                else:
                    continue
                break
        else:
            try:
                await page.screenshot(path=os.path.join(os.path.dirname(__file__), "..", "output", "debug_list.png"))
            except Exception:
                pass

    if enabled:
        current_scroll = 0
        previous_count = 0
        scrolls_without_new = 0
        small_scroll_js = "window.scrollBy({ top: 500, behavior: 'smooth' })" if smooth_scroll else "window.scrollBy(0, 500)"
        while current_scroll < max_scrolls:
            await page.evaluate(scroll_js)
            delay = random.randint(scroll_delay_ms, scroll_delay_ms + 1500) if smooth_scroll else scroll_delay_ms
            await page.wait_for_timeout(delay)
            try:
                loaded = await page.query_selector_all(selector)
                count = len(loaded)
            except Exception:
                count = 0
            if count > previous_count:
                previous_count = count
                current_scroll += 1
                scrolls_without_new = 0
            else:
                scrolls_without_new += 1
                if scrolls_without_new >= scrolls_without_new_items_limit:
                    break
                await page.evaluate(small_scroll_js)
                await page.wait_for_timeout(max(scroll_delay_ms // 2, 1000))

    # 方案 1B：若开启 debug，在关闭 page 前保存最小可复现样本到 debug_html/<site_id>/
    if opts and opts.get("debug"):
        try:
            from core.debug_capture import save_minimal_sample
            config_with_site = dict(config)
            if "site_id" not in config_with_site:
                config_with_site["site_id"] = opts.get("site_id", "unknown")
            await save_minimal_sample(page, config_with_site)
        except Exception as e:
            print(f"[fetch] debug_capture failed: {e}")

    content = await page.content()
    await page.close()
    return content


async def get_list_page(
    context: Any,
    url: str,
    config: dict,
    opts: Optional[Dict[str, Any]] = None,
) -> str:
    """获取列表页 HTML。mode=playwright 时使用 context。opts.debug=True 时保存最小可复现样本到 debug_html/<site_id>/。"""
    fetch_cfg = config.get("fetch") or {}
    mode = fetch_cfg.get("mode", "playwright")
    list_cfg = config.get("list") or {}
    scroll_cfg = fetch_cfg.get("scroll") or {}
    product_selector = list_cfg.get("selectors", {}).get("product_container") or scroll_cfg.get("wait_selector")
    wait_selector = fetch_cfg.get("wait_for_selector") or product_selector
    max_scrolls = scroll_cfg.get("max_scrolls", 8)
    scroll_delay_ms = scroll_cfg.get("scroll_delay_ms", 2000)
    wait_timeout_ms = fetch_cfg.get("wait_timeout_ms", 20000)

    if mode == "playwright":
        return await _get_list_page_playwright(
            context,
            url,
            config,
            referer=config.get("base_url"),
            product_selector=wait_selector,
            max_scrolls=max_scrolls,
            scroll_delay_ms=scroll_delay_ms,
            wait_timeout_ms=wait_timeout_ms,
            opts=opts,
        )
    # requests 模式暂不实现滚动，仅单次 GET
    raise NotImplementedError("fetch.mode=requests not implemented in get_list_page (use playwright)")


async def fetch_detail_page(context: Any, url: str, config: dict) -> Optional[str]:
    """用同一 context 打开详情页，取 HTML，避免 403。支持 wait_for_selector 等待 JS 渲染。"""
    page = await context.new_page()
    detail_cfg = config.get("detail") or {}
    timeout_ms = detail_cfg.get("timeout_ms", 15000)
    wait_ms = detail_cfg.get("wait_after_load_ms", 0)
    wait_selector = detail_cfg.get("wait_for_selector")
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
        if wait_ms:
            await page.wait_for_timeout(wait_ms)
        if wait_selector:
            try:
                # state="attached" 只要求元素在 DOM 中，不要求可见（应对未完全渲染或隐藏的区块）
                await page.wait_for_selector(
                    wait_selector, timeout=timeout_ms, state="attached"
                )
            except Exception as e:
                print(f"[fetch] detail wait_for_selector failed {url[:50]}...: {e}")
        content = await page.content()
        return content
    except Exception as e:
        print(f"[fetch] detail page failed {url[:60]}...: {e}")
        return None
    finally:
        await page.close()


async def create_browser_context(config: dict):
    """创建 Playwright 浏览器与 context，供 Pipeline 持有并在列表+详情中复用。只关 browser，不调 playwright.stop() 避免 deadlock。"""
    from playwright.async_api import async_playwright

    fetch_cfg = config.get("fetch") or {}
    headless = fetch_cfg.get("headless", True)
    stealth = fetch_cfg.get("stealth", False)
    p = await async_playwright().start()

    args = ["--disable-http2"]
    if stealth:
        args.extend([
            "--disable-blink-features=AutomationControlled",
            "--disable-features=IsolateOrigins,site-per-process",
        ])
    launch_options = {"headless": headless, "args": args}
    if stealth and fetch_cfg.get("use_chrome"):
        launch_options["channel"] = "chrome"  # 使用系统安装的 Chrome，指纹更接近真人
    browser = await p.chromium.launch(**launch_options)

    if stealth:
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            locale="en-US",
            user_agent=fetch_cfg.get("user_agent") or STEALTH_UA,
            extra_http_headers={
                "Accept-Language": "en-US,en;q=0.9",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "none",
                "Upgrade-Insecure-Requests": "1",
            },
        )
        await context.add_init_script(STEALTH_INIT_SCRIPT)
    else:
        context = await browser.new_context(user_agent=DEFAULT_UA)
    return context, browser
