# -*- coding: utf-8 -*-
"""CLI：python -m arw_github <repo_url> --out <dir>"""
from __future__ import annotations

import argparse
import json
import sys

from arw_github.fetch_bundle import fetch_repo_bundle


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="ARW GitHub 仓资产抓取")
    p.add_argument("url", help="https://github.com/owner/repo")
    p.add_argument("--out", required=True, help="输出根目录（将写 .cache/github 或子目录）")
    p.add_argument("--kind", default=None)
    args = p.parse_args(argv)
    result = fetch_repo_bundle(args.url, cache_root=args.out, kind=args.kind)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
