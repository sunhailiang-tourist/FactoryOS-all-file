# -*- coding: utf-8 -*-
"""
CLI：python -m arw_crawler <url> [--timeout 30] [--markdown-only] [--pretty]
"""
from __future__ import annotations

import argparse
import json
import sys

from arw_crawler.fetch import fetch_markdown


def main(argv: list[str] | None = None) -> int:
    """CLI 入口；ok→0，失败→2。"""
    p = argparse.ArgumentParser(description="ARW crawler · Crawl4AI+Playwright")
    p.add_argument("url", help="http(s) URL")
    p.add_argument("--timeout", type=float, default=30.0)
    p.add_argument("--markdown-only", action="store_true")
    p.add_argument("--pretty", action="store_true")
    args = p.parse_args(argv)

    result = fetch_markdown(args.url, timeout_sec=args.timeout)
    if args.markdown_only:
        if not result.get("ok"):
            print(result.get("detail") or result.get("error") or "failed", file=sys.stderr)
            return 2
        print(result.get("markdown") or "")
        return 0

    if args.pretty:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(result, ensure_ascii=False))
    return 0 if result.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
