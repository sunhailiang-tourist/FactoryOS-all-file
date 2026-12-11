"""
从状态码.yaml 生成前端 TypeScript 常量。

作用：保证 SMART M4 前后端同源；禁止手改 generated 文件当真源。
上游：CI / 开发者改 yaml 后执行。
下游：前端-web/src/generated/statusCodes.ts
"""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]  # agents-to-system-design
YAML = ROOT / "03-机读契约" / "状态码.yaml"
OUT = ROOT / "07-工程实现" / "前端-web" / "src" / "generated" / "statusCodes.ts"


def main() -> None:
    doc = yaml.safe_load(YAML.read_text(encoding="utf-8"))
    codes = doc["codes"]
    lines = [
        "// 由 scripts/gen_status_codes_ts.py 生成 — 禁止手改",
        "// 真源：03-机读契约/状态码.yaml",
        "",
        "export const ARW_STATUS_CODES = {",
    ]
    for c in codes:
        lines.append(f'  {c["code"]}: "{c["code"]}",')
    lines.append("} as const;")
    lines.append("")
    lines.append("export type ArwStatusCode = keyof typeof ARW_STATUS_CODES;")
    lines.append("")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {OUT} ({len(codes)} codes)")


if __name__ == "__main__":
    main()
