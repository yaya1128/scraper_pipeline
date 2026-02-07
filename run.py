# -*- coding: utf-8 -*-
"""
唯一入口：解析参数（URL 或 site_id），调用通用 Pipeline。
用法:
  python run.py --url "https://shop.lululemon.com/c/women-we-made-too-much/n16o10z8mhd"
  python run.py --site lululemon
  python run.py --site chanel --no-detail
  python run.py --site chanel --print   # 把每条爬取结果都打印到终端
"""
import argparse
import asyncio
import json
import os
import sys

# 保证项目根在 path 中
_ROOT = os.path.dirname(os.path.abspath(__file__))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)


def main():
    parser = argparse.ArgumentParser(description="Multi-site scraper pipeline")
    parser.add_argument("--url", type=str, help="List page URL (used to resolve site_id and fetch)")
    parser.add_argument("--site", type=str, help="Site ID (e.g. lululemon, chanel). If --url is also set, URL is used for fetch.")
    parser.add_argument("--no-detail", action="store_true", help="Skip detail page fetch")
    parser.add_argument("--debug", action="store_true", help="Save minimal HTML sample to debug_html/<site_id>/ (overview.png, meta.json, minimal.html)")
    parser.add_argument("--output-dir", type=str, default=None, help="Output directory (default: ./output)")
    parser.add_argument("--print", dest="print_products", action="store_true", help="Print every scraped product to terminal")
    args = parser.parse_args()

    if not args.url and not args.site:
        parser.error("need --url or --site")
    url = args.url
    site_id = args.site
    if args.output_dir is None:
        args.output_dir = os.path.join(_ROOT, "output")

    opts = {
        "fetch_detail": not args.no_detail,
        "output_dir": args.output_dir,
        "debug": args.debug,
    }

    from core.pipeline import run as run_pipeline

    try:
        products = asyncio.run(run_pipeline(url=url, site_id=site_id, opts=opts))
    except Exception as e:
        print(f"Pipeline error: {e}")
        raise
    if args.print_products and products:
        # 去掉 None 值便于阅读
        def drop_none(d):
            return {k: v for k, v in d.items() if v is not None}
        for i, p in enumerate(products, 1):
            print(f"\n--- Product {i}/{len(products)} ---")
            print(json.dumps(drop_none(p), ensure_ascii=False, indent=2))
    print(f"\nDone: {len(products)} products")
    return products


if __name__ == "__main__":
    main()
