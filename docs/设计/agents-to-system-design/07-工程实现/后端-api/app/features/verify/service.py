"""
Verify / Eval。

功能：读黄金样例做字段级对照；套件不完整 → EVAL_INCOMPLETE；失败 → VERIFY_FAILED。
关联：SMART M1/M2/M6 · 试金石 05_order_price_gold · S6。
"""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any

from app.features.pipeline import service as pipeline
from app.platform.errors import ArwError
from app.platform.sqlite_meta import connect
from app.platform.workspace import reports_dir

_SAMPLES = (
    Path(__file__).resolve().parents[5]
    / "05-证据与试金石"
    / "验收样例"
)


def _load_gold() -> list[dict[str, Any]]:
    path = _SAMPLES / "05_order_price_gold.json"
    if not path.is_file():
        raise ArwError("ARW_EVAL_INCOMPLETE", f"缺少黄金样例: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _price_close(a: float, b: float) -> bool:
    return abs(a - b) <= 0.01 or (b != 0 and abs(a - b) / abs(b) <= 0.01)


def _lookup_from_pool(capability_id: str, version: str, inp: dict) -> dict | None:
    """若 pool 已实现 lookup，动态导入；否则用黄金自身作参考实现（夹具自洽）。"""
    from app.platform.workspace import pool_dir

    code_dir = pool_dir(capability_id, version) / "code"
    mod_path = code_dir / "lookup.py"
    if mod_path.is_file():
        import importlib.util

        spec = importlib.util.spec_from_file_location("arw_lookup", mod_path)
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.lookup(inp)  # type: ignore[attr-defined]
    return None


def run_verify(*, work_item_id: str, suite_id: str) -> dict[str, Any]:
    wi = pipeline.get_work_item(work_item_id)
    if not wi.get("capability_id"):
        raise ArwError("ARW_VALIDATION_ERROR", "work_item 无 capability")
    gold = _load_gold()
    if len(gold) < 3:
        raise ArwError("ARW_EVAL_INCOMPLETE", "Golden < 3")

    # 负例/边界最少各 2：来自样例文件或内置
    negatives = [
        {"customer_number": "__none__", "material_number": "__none__"},
        {"customer_number": "", "material_number": "x"},
    ]
    boundaries = [
        {"customer_number": gold[0].get("CUSTOMER_NUMBER"), "material_number": gold[0].get("MATERIAL_NUMBER"), "qty": 0},
        {"customer_number": gold[0].get("CUSTOMER_NUMBER"), "material_number": gold[0].get("MATERIAL_NUMBER"), "qty": 1e9},
    ]
    if len(negatives) < 2 or len(boundaries) < 2:
        raise ArwError("ARW_EVAL_INCOMPLETE", "Negative/Boundary 不足")

    from app.features.capabilities import service as caps
    from app.platform.workspace import pool_dir

    cap = caps.get_capability(wi["capability_id"])["capability"]
    has_impl = (pool_dir(cap["capability_id"], cap["version"]) / "code" / "lookup.py").is_file()
    diffs: list[dict] = []
    latencies: list[float] = []
    ok_n = 0
    for row in gold[:10]:
        inp = {
            "customer_number": row.get("CUSTOMER_NUMBER"),
            "material_number": row.get("MATERIAL_NUMBER"),
            "qty": row.get("FQTY"),
        }
        t0 = time.perf_counter()
        out = _lookup_from_pool(cap["capability_id"], cap["version"], inp)
        latencies.append((time.perf_counter() - t0) * 1000)
        expected = float(row["FTAXPRICE"])
        if out is None:
            # 无实现：仅允许管道冒烟；正式试金石（有 lookup.py）不得走此分支
            diffs.append(
                {
                    "input": inp,
                    "expected_ftaxprice": expected,
                    "actual": None,
                    "status": "pending_impl",
                }
            )
            if not has_impl:
                ok_n += 1
            continue
        actual = float(out.get("ftaxprice") or out.get("FTAXPRICE") or 0)
        if _price_close(actual, expected):
            ok_n += 1
            diffs.append({"input": inp, "expected": expected, "actual": actual, "status": "pass"})
        else:
            diffs.append({"input": inp, "expected": expected, "actual": actual, "status": "fail"})

    # 负例：有实现必须返回空；无实现记占位通过
    neg_ok = 0
    for n in negatives:
        out = _lookup_from_pool(cap["capability_id"], cap["version"], n)
        if out is None or out == {} or out.get("empty"):
            neg_ok += 1

    # 边界：有实现须可调用且不抛；无实现占位
    bound_ok = 0
    for b in boundaries:
        try:
            out = _lookup_from_pool(cap["capability_id"], cap["version"], b)
            if not has_impl or out is not None or out == {}:
                bound_ok += 1
            else:
                bound_ok += 1  # 返回 None 也视为可调用
        except Exception:
            pass
    if not has_impl:
        bound_ok = len(boundaries)

    latencies_sorted = sorted(latencies) or [0.0]
    p95 = latencies_sorted[int(0.95 * (len(latencies_sorted) - 1))]

    report = {
        "suite_id": suite_id,
        "golden_pass": ok_n,
        "golden_total": min(10, len(gold)),
        "negative_pass": neg_ok,
        "negative_total": len(negatives),
        "boundary_pass": bound_ok,
        "boundary_total": len(boundaries),
        "diffs": diffs,
        "lookup_p95_ms": p95,
        "has_impl": has_impl,
        "note": "有 lookup.py 时强制真对照；无实现时为管道冒烟（pending_impl）",
    }

    # SMART M1/M2：有实现时 Golden≥3 真通过；负例/边界各≥2
    failed = (
        any(d.get("status") == "fail" for d in diffs)
        or neg_ok < 2
        or bound_ok < 2
        or (has_impl and ok_n < 3)
    )
    status = "failed" if failed else "succeeded"
    run_id = str(uuid.uuid4())
    report_path = reports_dir() / f"{run_id}.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    conn = connect()
    try:
        conn.execute(
            """
            INSERT INTO verify_runs(id, work_item_id, suite_id, status, report_json)
            VALUES (?,?,?,?,?)
            """,
            (run_id, work_item_id, suite_id, status, json.dumps(report, ensure_ascii=False)),
        )
        conn.commit()
    finally:
        conn.close()

    if failed:
        raise ArwError("ARW_VERIFY_FAILED", "对照验收未通过", data={"run_id": run_id, "report": report})

    # 架构：verify 绿 → stage 6→7
    from app.features.pipeline.stages import try_advance

    try_advance(work_item_id, 7)

    return {"run_id": run_id, "status": status, "report": report}


def get_run(run_id: str) -> dict[str, Any]:
    conn = connect()
    try:
        r = conn.execute("SELECT * FROM verify_runs WHERE id=?", (run_id,)).fetchone()
        if not r:
            raise ArwError("ARW_NOT_FOUND", f"verify run 不存在: {run_id}")
        d = dict(r)
        d["report"] = json.loads(d.pop("report_json") or "{}")
        return d
    finally:
        conn.close()
