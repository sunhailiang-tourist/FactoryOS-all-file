"""
P0 集成测：只读库现场查价 ↔ 黄金样例（≥3）。

库不可达 / 无销售订单表账套时 skip（显式），不假装通过。
标记：pytest.mark.integration
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from adapters.db_readonly import load_config_from_env, probe_readonly, query

ROOT = Path(__file__).resolve().parents[3]
GOLD = ROOT / "05-证据与试金石" / "验收样例" / "05_order_price_gold.json"
# 样例报告曾锁定的账套（当 .env 默认库无业务表时回退探测）
_CANDIDATE_DBS = ("AIS20260911155836", "AIS20260911171055")


def _price_close(a: float, b: float) -> bool:
    return abs(a - b) <= 0.01 or (b != 0 and abs(a - b) / abs(b) <= 0.01)


def _db_reachable() -> bool:
    try:
        return bool(probe_readonly().get("reachable"))
    except Exception:
        return False


def _resolve_sales_db() -> str | None:
    """定位含 T_SAL_ORDER 的账套库。"""
    cfg = load_config_from_env()
    tried = [cfg.database, *[d for d in _CANDIDATE_DBS if d != cfg.database]]
    for db in tried:
        try:
            rows = query(
                """
                SELECT TOP 1 TABLE_NAME
                FROM INFORMATION_SCHEMA.TABLES
                WHERE TABLE_NAME = 'T_SAL_ORDER'
                """,
                database=db,
                limit_preview=1,
            )
            if rows:
                return db
        except Exception:
            continue
    return None


@pytest.mark.integration
def test_live_sql_order_price_matches_gold_at_least_3():
    if not _db_reachable():
        pytest.skip("目标 SQL Server 不可达，跳过现场对照（非静默成功）")

    db = _resolve_sales_db()
    if not db:
        pytest.skip("可达但未找到含 T_SAL_ORDER 的账套库，跳过现场对照")

    gold = json.loads(GOLD.read_text(encoding="utf-8"))
    assert len(gold) >= 3

    matched = 0
    diffs: list[dict] = []
    sql = """
    SELECT TOP 1
      o.FBILLNO,
      ef.FTAXPRICE,
      ef.FPRICE
    FROM T_SAL_ORDER o
    INNER JOIN T_SAL_ORDERENTRY e ON o.FID = e.FID
    INNER JOIN T_SAL_ORDERENTRY_F ef ON e.FENTRYID = ef.FENTRYID
    INNER JOIN T_BD_CUSTOMER c ON o.FCUSTID = c.FCUSTID
    INNER JOIN T_BD_MATERIAL m ON e.FMATERIALID = m.FMATERIALID
    WHERE c.FNUMBER = %s
      AND m.FNUMBER = %s
      AND o.FDOCUMENTSTATUS = 'C'
    ORDER BY o.FDATE DESC, e.FENTRYID DESC
    """
    for row in gold[:20]:
        cust = row.get("CUSTOMER_NUMBER")
        mat = row.get("MATERIAL_NUMBER")
        expected = float(row["FTAXPRICE"])
        if not cust or not mat:
            continue
        try:
            rows = query(sql, params=(cust, mat), database=db, limit_preview=5)
        except Exception as exc:
            diffs.append({"cust": cust, "mat": mat, "error": str(exc)[:120]})
            continue
        if not rows:
            diffs.append({"cust": cust, "mat": mat, "error": "no_row"})
            continue
        actual = float(rows[0].get("FTAXPRICE") or 0)
        ok = _price_close(actual, expected)
        diffs.append(
            {"cust": cust, "mat": mat, "expected": expected, "actual": actual, "ok": ok, "db": db}
        )
        if ok:
            matched += 1
        if matched >= 3:
            break

    assert matched >= 3, f"现场对照不足 3 条(db={db}): matched={matched}, detail={diffs[:8]}"
