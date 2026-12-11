# -*- coding: utf-8 -*-
"""
爬虫 RPC 入口（供 API 子进程调用，避免跨 Python 版本混装 site-packages）。

用法：
  PYTHONPATH=<爬虫根> .venv/bin/python -m arw_crawler.rpc status
  PYTHONPATH=<爬虫根> .venv/bin/python -m arw_crawler.rpc start
  PYTHONPATH=<爬虫根> .venv/bin/python -m arw_crawler.rpc fetch <url> [--timeout 30] [--profile prune] [--query kw]
"""
from __future__ import annotations

import argparse
import json
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="arw_crawler.rpc")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="探活")
    p_start = sub.add_parser("start", help="热身拉起")
    p_start.add_argument("--timeout", type=float, default=90.0)

    p_fetch = sub.add_parser("fetch", help="抓取 URL")
    p_fetch.add_argument("url")
    p_fetch.add_argument("--timeout", type=float, default=30.0)
    p_fetch.add_argument("--profile", default="prune")
    p_fetch.add_argument("--query", default="")

    args = parser.parse_args(argv)
    if args.cmd == "status":
        from arw_crawler.service import get_status

        print(json.dumps(get_status(), ensure_ascii=False))
        return 0
    if args.cmd == "start":
        from arw_crawler.service import start_service

        print(json.dumps(start_service(timeout_sec=float(args.timeout)), ensure_ascii=False))
        return 0
    if args.cmd == "fetch":
        from arw_crawler.fetch import fetch_markdown

        q = str(args.query or "").strip() or None
        print(
            json.dumps(
                fetch_markdown(
                    args.url,
                    timeout_sec=float(args.timeout),
                    profile=str(args.profile or "prune"),
                    query=q,
                ),
                ensure_ascii=False,
            )
        )
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
