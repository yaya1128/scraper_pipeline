# -*- coding: utf-8 -*-
"""
快速查看 9 站爬虫效果：依次用 --no-detail 跑列表页，汇总商品数量与输出路径。
用法: python check_sites.py
       python check_sites.py --site lululemon   # 只跑一站
"""
import asyncio
import os
import sys

_ROOT = os.path.dirname(os.path.abspath(__file__))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

SITE_IDS = [
    "lululemon",
    "louisvuitton",
    "chanel",
    "dior",
    "gucci",
    "prada",
    "ysl",
    "balenciaga",
    "fendi",
    "miumiu",
]


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Check scraping effect for 9 sites")
    parser.add_argument("--site", type=str, help="Only run this site_id")
    parser.add_argument("--with-detail", action="store_true", help="Lululemon: fetch detail pages (slower)")
    parser.add_argument("--debug", action="store_true", help="Save minimal HTML sample to debug_html/<site_id>/ per site")
    args = parser.parse_args()

    sites = [args.site] if args.site else SITE_IDS
    if args.site and args.site not in SITE_IDS:
        print(f"Unknown site: {args.site}. Use one of: {', '.join(SITE_IDS)}")
        return

    from core.pipeline import run as run_pipeline

    output_dir = os.path.join(_ROOT, "output")
    os.makedirs(output_dir, exist_ok=True)

    results = []
    for site_id in sites:
        fetch_detail = args.with_detail and site_id == "lululemon"
        opts = {
            "fetch_detail": fetch_detail,
            "output_dir": output_dir,
            "debug": args.debug,
        }
        print(f"\n--- {site_id} ---")
        try:
            products = asyncio.run(run_pipeline(url=None, site_id=site_id, opts=opts))
            n = len(products)
            from datetime import datetime
            date = datetime.now().strftime("%Y-%m-%d")
            path = os.path.join(output_dir, f"{site_id}_{date}.json")
            results.append((site_id, n, path))
            print(f"  count: {n}  ->  {path}")
        except Exception as e:
            results.append((site_id, f"ERROR: {e}", ""))
            print(f"  ERROR: {e}")

    print("\n========== 汇总 ==========")
    for site_id, count_or_err, path in results:
        print(f"  {site_id}: {count_or_err}")
        if path and os.path.isfile(path):
            print(f"          -> {path}")


if __name__ == "__main__":
    main()
