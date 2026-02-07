#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
步骤 1：用 Selenium 单独验证 LV 列表页能否拿到商品。
用于判断是否为「Playwright 被检测」导致不渲染；若本脚本能拿到商品，再集成 Selenium 到 pipeline。
运行: python3 test_lv_selenium.py
可选: python3 test_lv_selenium.py --interactive  保持浏览器打开，按回车后关闭
"""
import argparse
import os
import sys
import time

# 项目根目录
_ROOT = os.path.dirname(os.path.abspath(__file__))
_OUTPUT_DIR = os.path.join(_ROOT, "output")


def run_test(interactive: bool = False) -> bool:
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
    except ImportError:
        print("请先安装: pip install selenium")
        return False

    url = "https://my.louisvuitton.com/eng-my/women/lv-mirage/_/N-tnit7hz"
    selector = "li.lv-product-list__item"
    wait_timeout = 45

    chrome_options = Options()
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option("useAutomationExtension", False)
    chrome_options.add_argument(
        "user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    chrome_options.add_argument("--disable-gpu")
    if not interactive:
        chrome_options.add_argument("--headless=new")

    print(f"[test_lv_selenium] 访问: {url}")
    print(f"[test_lv_selenium] 等待选择器: {selector} (超时 {wait_timeout}s)")

    driver = None
    try:
        driver = webdriver.Chrome(options=chrome_options)
        driver.execute_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )

        driver.get(url)
        time.sleep(5)

        print(f"[test_lv_selenium] 页面标题: {driver.title}")

        page_source = driver.page_source
        if "access denied" in page_source.lower() or "captcha" in page_source.lower():
            print("[test_lv_selenium] 可能被拦截或有验证码")
            os.makedirs(_OUTPUT_DIR, exist_ok=True)
            driver.save_screenshot(os.path.join(_OUTPUT_DIR, "lv_blocked.png"))
            print(f"[test_lv_selenium] 已保存截图: output/lv_blocked.png")
            return False

        wait = WebDriverWait(driver, wait_timeout)
        products = wait.until(
            EC.presence_of_all_elements_located((By.CSS_SELECTOR, selector))
        )
        count = len(products)
        print(f"[test_lv_selenium] 找到 {count} 个商品")

        for i, product in enumerate(products[:3]):
            try:
                name_el = product.find_element(By.CSS_SELECTOR, ".lv-product-card__name a")
                price_el = product.find_element(By.CSS_SELECTOR, ".lv-price .notranslate")
                print(f"  {i + 1}. {name_el.text.strip()} - {price_el.text.strip()}")
            except Exception as e:
                print(f"  {i + 1}. 解析失败: {e}")

        if interactive:
            print("\n按回车关闭浏览器...")
            input()
        return True

    except Exception as e:
        print(f"[test_lv_selenium] 等待商品失败: {e}")

        os.makedirs(_OUTPUT_DIR, exist_ok=True)
        if driver:
            try:
                driver.save_screenshot(os.path.join(_OUTPUT_DIR, "lv_no_products.png"))
                print(f"[test_lv_selenium] 已保存截图: output/lv_no_products.png")
            except Exception:
                pass
            try:
                with open(
                    os.path.join(_OUTPUT_DIR, "lv_page.html"),
                    "w",
                    encoding="utf-8",
                ) as f:
                    f.write(driver.page_source)
                print(f"[test_lv_selenium] 已保存 HTML: output/lv_page.html")
            except Exception:
                pass

        if interactive and driver:
            print("\n按回车关闭浏览器...")
            input()
        return False

    finally:
        if driver:
            driver.quit()


def main():
    parser = argparse.ArgumentParser(description="Selenium 验证 LV 列表页")
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="有头模式并保持浏览器打开直到按回车",
    )
    args = parser.parse_args()

    ok = run_test(interactive=args.interactive)
    if ok:
        print("\n结论: Selenium 能拿到商品，可考虑在 pipeline 中为 LV 启用 mode=selenium")
    else:
        print("\n结论: Selenium 也未拿到商品，需排查地域/验证码/前端逻辑，暂不必集成 Selenium")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
