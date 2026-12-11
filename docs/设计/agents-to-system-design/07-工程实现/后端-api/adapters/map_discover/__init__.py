"""
功能目录发现 Adapter。

作用：从目标库金蝶菜单元数据抓取**全量**系统/模块/功能目录，并标可独立闭环候选。
业务关联：先全景目录 → 人点选 → 再真逆向（禁止夹具冒充主路径）。
上游：projects.discover_map。下游：db_readonly 只读查询。
关联文档：产品设计-V1-项目地图HITL.md。
"""

from __future__ import annotations

import os
import re
from typing import Any

from adapters.db_readonly import MssqlConfig, query
from app.platform.errors import ArwError

_SOURCE = "sql:T_META_CONSOLEDETAIL"

# 全量功能：LEFT JOIN + 名称回退，不丢孤儿菜单 / 非 2052 语种
_FUNCTIONS_SQL = """
SELECT
  ISNULL(CAST(sf.FSUBSYSTEMID AS NVARCHAR(64)), N'__nosub__') AS subsystem_id,
  COALESCE(ssl.FNAME, ssl_any.FNAME, N'(未归属子系统)') AS subsystem_name,
  ISNULL(CAST(d.FSUBFUNCID AS NVARCHAR(64)), N'__nomod__') AS module_id,
  COALESCE(sfl.FNAME, sfl_any.FNAME, N'(未挂模块)') AS module_name,
  d.FDETAILFUNCID AS menu_id,
  COALESCE(
    NULLIF(LTRIM(RTRIM(dl.FNAME)), N''),
    NULLIF(LTRIM(RTRIM(dl_any.FNAME)), N''),
    NULLIF(LTRIM(RTRIM(CAST(d.FOBJECTID AS NVARCHAR(200)))), N''),
    CAST(d.FDETAILFUNCID AS NVARCHAR(64))
  ) AS menu_name,
  d.FOBJECTID AS form_id,
  d.FTYPE AS menu_type,
  d.FSEQ AS seq,
  d.FVISIBLE AS visible_flag
FROM T_META_CONSOLEDETAIL d
LEFT JOIN T_META_CONSOLEDETAIL_L dl
  ON dl.FDETAILFUNCID = d.FDETAILFUNCID AND dl.FLOCALEID = 2052
OUTER APPLY (
  SELECT TOP 1 FNAME FROM T_META_CONSOLEDETAIL_L x
  WHERE x.FDETAILFUNCID = d.FDETAILFUNCID
    AND x.FNAME IS NOT NULL AND LTRIM(RTRIM(x.FNAME)) <> N''
  ORDER BY CASE WHEN x.FLOCALEID = 2052 THEN 0 ELSE 1 END, x.FLOCALEID
) dl_any
LEFT JOIN T_META_CONSOLESUBFUNC sf ON sf.FSUBFUNCID = d.FSUBFUNCID
LEFT JOIN T_META_CONSOLESUBFUNC_L sfl
  ON sfl.FSUBFUNCID = sf.FSUBFUNCID AND sfl.FLOCALEID = 2052
OUTER APPLY (
  SELECT TOP 1 FNAME FROM T_META_CONSOLESUBFUNC_L y
  WHERE y.FSUBFUNCID = d.FSUBFUNCID
    AND y.FNAME IS NOT NULL AND LTRIM(RTRIM(y.FNAME)) <> N''
  ORDER BY CASE WHEN y.FLOCALEID = 2052 THEN 0 ELSE 1 END, y.FLOCALEID
) sfl_any
LEFT JOIN T_META_SUBSYSTEM_L ssl
  ON ssl.FID = sf.FSUBSYSTEMID AND ssl.FLOCALEID = 2052
OUTER APPLY (
  SELECT TOP 1 FNAME FROM T_META_SUBSYSTEM_L z
  WHERE z.FID = sf.FSUBSYSTEMID
    AND z.FNAME IS NOT NULL AND LTRIM(RTRIM(z.FNAME)) <> N''
  ORDER BY CASE WHEN z.FLOCALEID = 2052 THEN 0 ELSE 1 END, z.FLOCALEID
) ssl_any
ORDER BY subsystem_name, module_name, d.FSEQ, menu_name
"""

# 全量模块（含零菜单模块）
_MODULES_SQL = """
SELECT
  ISNULL(CAST(sf.FSUBSYSTEMID AS NVARCHAR(64)), N'__nosub__') AS subsystem_id,
  COALESCE(ssl.FNAME, ssl_any.FNAME, N'(未归属子系统)') AS subsystem_name,
  CAST(sf.FSUBFUNCID AS NVARCHAR(64)) AS module_id,
  COALESCE(sfl.FNAME, sfl_any.FNAME, N'(未命名模块)') AS module_name
FROM T_META_CONSOLESUBFUNC sf
LEFT JOIN T_META_CONSOLESUBFUNC_L sfl
  ON sfl.FSUBFUNCID = sf.FSUBFUNCID AND sfl.FLOCALEID = 2052
OUTER APPLY (
  SELECT TOP 1 FNAME FROM T_META_CONSOLESUBFUNC_L y
  WHERE y.FSUBFUNCID = sf.FSUBFUNCID
    AND y.FNAME IS NOT NULL AND LTRIM(RTRIM(y.FNAME)) <> N''
  ORDER BY CASE WHEN y.FLOCALEID = 2052 THEN 0 ELSE 1 END, y.FLOCALEID
) sfl_any
LEFT JOIN T_META_SUBSYSTEM_L ssl
  ON ssl.FID = sf.FSUBSYSTEMID AND ssl.FLOCALEID = 2052
OUTER APPLY (
  SELECT TOP 1 FNAME FROM T_META_SUBSYSTEM_L z
  WHERE z.FID = sf.FSUBSYSTEMID
    AND z.FNAME IS NOT NULL AND LTRIM(RTRIM(z.FNAME)) <> N''
  ORDER BY CASE WHEN z.FLOCALEID = 2052 THEN 0 ELSE 1 END, z.FLOCALEID
) ssl_any
"""

_COUNT_DETAIL_SQL = "SELECT COUNT(*) AS c FROM T_META_CONSOLEDETAIL"
_COUNT_SUBFUNC_SQL = "SELECT COUNT(*) AS c FROM T_META_CONSOLESUBFUNC"

_NON_LOOP = ("设置", "配置", "参数", "权限", "日志", "导入", "导出", "打印模板", "初始化", "分配")
_REPORT = ("报表", "分析表", "看板", "仪表盘")
_LOOP_HINT = ("查询", "回查", "列表", "明细", "单据", "订单", "录入", "维护")


def discover_candidate_tree(
    *,
    system_label: str,
    sql_cfg: MssqlConfig | None = None,
    mode: str | None = None,
) -> list[dict[str, Any]]:
    """
    产出全量功能目录候选树。

    功能：默认只读查金蝶菜单表；覆盖率必须对齐 T_META_CONSOLEDETAIL / SUBFUNC 行数。
    业务含义：真实系统功能目录，供 HITL 后点选开拆。
    """
    mode = (mode or os.environ.get("ARW_DISCOVER_MODE") or "live").strip().lower()
    if mode == "fixture":
        return _fixture_tree(system_label)

    if sql_cfg is None:
        raise ArwError("ARW_VALIDATION_ERROR", "全量目录抓取需要项目 SQL 连接配置")

    try:
        expect_fn = int(query(_COUNT_DETAIL_SQL, cfg=sql_cfg, limit_preview=1)[0]["c"])
        expect_mod = int(query(_COUNT_SUBFUNC_SQL, cfg=sql_cfg, limit_preview=1)[0]["c"])
        fn_rows = query(_FUNCTIONS_SQL, cfg=sql_cfg, limit_preview=50000)
        mod_rows = query(_MODULES_SQL, cfg=sql_cfg, limit_preview=20000)
    except Exception as exc:  # noqa: BLE001
        raise ArwError(
            "ARW_TARGET_UNREACHABLE",
            f"全量菜单目录抓取失败: {exc}",
        ) from exc

    if not fn_rows:
        raise ArwError("ARW_NOT_FOUND", "目标库未查到菜单元数据（T_META_CONSOLEDETAIL）")

    if len(fn_rows) != expect_fn:
        raise ArwError(
            "ARW_CONFLICT",
            f"功能目录未全量：抓取 {len(fn_rows)} ≠ 表行数 {expect_fn}",
            data={"fetched": len(fn_rows), "expected": expect_fn},
        )
    if len(mod_rows) != expect_mod:
        raise ArwError(
            "ARW_CONFLICT",
            f"模块目录未全量：抓取 {len(mod_rows)} ≠ 表行数 {expect_mod}",
            data={"fetched": len(mod_rows), "expected": expect_mod},
        )

    return _rows_to_tree(
        system_label=system_label or "目标系统",
        fn_rows=fn_rows,
        mod_rows=mod_rows,
        coverage={"functions": expect_fn, "modules": expect_mod},
    )


def _classify_function(menu_name: str, form_id: str | None) -> dict[str, Any]:
    """裁定功能叶是否「可独立闭环」候选（启发式，人可改）。"""
    name = menu_name or ""
    fid = (form_id or "").strip()
    if not fid:
        return {
            "status": "suspect",
            "closed_loop": False,
            "confuse_with": "无 FormId，可能是分组入口或失效菜单",
            "verb": "",
        }
    if any(k in name for k in _NON_LOOP):
        return {
            "status": "draft",
            "closed_loop": False,
            "confuse_with": "设置/导入类，默认非独立业务闭环",
            "verb": "",
        }
    if any(k in name for k in _REPORT):
        return {
            "status": "draft",
            "closed_loop": False,
            "confuse_with": "报表类，默认先不当作最小闭环叶",
            "verb": "",
        }
    if any(k in name for k in _LOOP_HINT):
        verb = "lookup_" + re.sub(r"[^a-zA-Z0-9]+", "_", fid).strip("_").lower()[:48]
        return {
            "status": "draft",
            "closed_loop": True,
            "confuse_with": "机器标为可独立候选（有 FormId+查询类语义）；开拆前请人确认",
            "verb": verb,
        }
    return {
        "status": "draft",
        "closed_loop": False,
        "confuse_with": "有 FormId；是否独立闭环请业务裁定后勾选",
        "verb": "",
    }


def _rows_to_tree(
    *,
    system_label: str,
    fn_rows: list[dict[str, Any]],
    mod_rows: list[dict[str, Any]],
    coverage: dict[str, int],
) -> list[dict[str, Any]]:
    nodes: list[dict[str, Any]] = [
        {
            "temp_key": "sys",
            "parent_key": None,
            "kind": "system",
            "name": system_label,
            "status": "draft",
            "closed_loop": False,
            "source_hint": f"{_SOURCE};coverage={coverage}",
            "form_id": "",
        }
    ]
    seen_sub: set[str] = set()
    seen_mod: set[str] = set()

    def _ensure_sub(sub_id: str, sub_name: str) -> str:
        sub_key = f"sub:{sub_id}"
        if sub_id not in seen_sub:
            seen_sub.add(sub_id)
            nodes.append(
                {
                    "temp_key": sub_key,
                    "parent_key": "sys",
                    "kind": "subsystem",
                    "name": sub_name,
                    "status": "draft",
                    "closed_loop": False,
                    "source_hint": "sql:T_META_SUBSYSTEM",
                    "form_id": "",
                }
            )
        return sub_key

    def _ensure_mod(mod_id: str, mod_name: str, sub_id: str, sub_name: str) -> str:
        sub_key = _ensure_sub(sub_id, sub_name)
        mod_key = f"mod:{mod_id}"
        if mod_id not in seen_mod:
            seen_mod.add(mod_id)
            nodes.append(
                {
                    "temp_key": mod_key,
                    "parent_key": sub_key,
                    "kind": "module",
                    "name": mod_name,
                    "status": "draft",
                    "closed_loop": False,
                    "source_hint": "sql:T_META_CONSOLESUBFUNC",
                    "form_id": "",
                }
            )
        return mod_key

    # 先落全量模块（含空模块）
    for r in mod_rows:
        mod_id = str(r.get("module_id") or "")
        if not mod_id:
            continue
        _ensure_mod(
            mod_id,
            str(r.get("module_name") or mod_id),
            str(r.get("subsystem_id") or "__nosub__"),
            str(r.get("subsystem_name") or "(未归属子系统)"),
        )

    # 再落全量功能
    for r in fn_rows:
        mod_id = str(r.get("module_id") or "__nomod__")
        menu_id = str(r.get("menu_id") or "")
        if not menu_id:
            continue
        mod_key = _ensure_mod(
            mod_id,
            str(r.get("module_name") or mod_id),
            str(r.get("subsystem_id") or "__nosub__"),
            str(r.get("subsystem_name") or "(未归属子系统)"),
        )
        form_id = r.get("form_id")
        form_s = "" if form_id is None else str(form_id).strip()
        menu_name = str(r.get("menu_name") or menu_id)
        cls = _classify_function(menu_name, form_s or None)
        nodes.append(
            {
                "temp_key": f"fn:{menu_id}",
                "parent_key": mod_key,
                "kind": "function",
                "name": menu_name,
                "status": cls["status"],
                "closed_loop": cls["closed_loop"],
                "verb": cls["verb"],
                "confuse_with": cls["confuse_with"],
                "inputs": {"form_id": form_s} if form_s else {},
                "outputs": {},
                "gold_samples": [],
                "source_hint": f"{_SOURCE}:{form_s}" if form_s else _SOURCE,
                "form_id": form_s,
            }
        )

    return nodes


def _fixture_tree(system_label: str) -> list[dict[str, Any]]:
    """仅单测 / ARW_DISCOVER_MODE=fixture。"""
    root = system_label or "目标系统"
    return [
        {
            "temp_key": "sys",
            "parent_key": None,
            "kind": "system",
            "name": root,
            "status": "draft",
            "closed_loop": False,
            "source_hint": "fixture:root",
        },
        {
            "temp_key": "mod_sales",
            "parent_key": "sys",
            "kind": "module",
            "name": "销售管理",
            "status": "draft",
            "closed_loop": False,
            "source_hint": "fixture:menu",
        },
        {
            "temp_key": "fn_deal_price",
            "parent_key": "mod_sales",
            "kind": "function",
            "name": "销售订单成交价回查",
            "status": "draft",
            "closed_loop": True,
            "verb": "lookup_deal_price",
            "inputs": {"order_no": "string", "form_id": "SAL_SaleOrder"},
            "outputs": {"deal_price": "decimal"},
            "confuse_with": "fixture only",
            "gold_samples": [
                {"in": {"order_no": "SO-DEMO-1"}, "out": {"deal_price": 12.5}},
                {"in": {"order_no": "SO-DEMO-2"}, "out": {"deal_price": 0}},
                {"in": {"order_no": "SO-MISS"}, "out": {"deal_price": None}},
            ],
            "source_hint": "fixture:closed_loop",
            "form_id": "SAL_SaleOrder",
        },
        {
            "temp_key": "fn_deal_price_alias",
            "parent_key": "mod_sales",
            "kind": "function",
            "name": "销售订单（同 FormId 别名菜单）",
            "status": "draft",
            "closed_loop": True,
            "verb": "lookup_deal_price",
            "inputs": {"form_id": "SAL_SaleOrder"},
            "outputs": {},
            "confuse_with": "fixture dedupe",
            "gold_samples": [],
            "source_hint": "fixture:dedupe",
            "form_id": "SAL_SaleOrder",
        },
        {
            "temp_key": "fn_price_list",
            "parent_key": "mod_sales",
            "kind": "function",
            "name": "价目表最新价（存疑）",
            "status": "suspect",
            "closed_loop": False,
            "confuse_with": "fixture only",
            "gold_samples": [],
            "source_hint": "fixture:suspect",
            "form_id": "",
        },
    ]


__all__ = ["discover_candidate_tree"]
