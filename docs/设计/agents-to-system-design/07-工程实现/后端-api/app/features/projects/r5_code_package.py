# -*- coding: utf-8 -*-
"""
R5 独立可执行功能包生成与黄金对齐（叶真源=`R5/代码包/`）。

作用：按落地文档生成 MVC + sql/ + scripts/；决议 FieldKeys；黄金与 EQ/local_db 对齐。
业务关联：架构落地-优化步骤-真逆向R5独立可执行功能包.md。
上游：reverse_jobs.run_r5_code_and_live_verify。
下游：功能叶代码包 · live_verify.json · data/capability.sqlite。
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any

# 叶包必备相对路径（DoD / 单测全量断言；禁止再只落 lookup 骨架）
REQUIRED_RELPATHS: tuple[str, ...] = (
    "index.py",
    "lookup.py",
    "register.json",
    "capability.ct.json",
    "requirements.txt",
    "readme.md",
    "controller/query_controller.py",
    "service/bill_query_service.py",
    "model/query_models.py",
    "db/业务/execute_bill_query.py",
    "db/业务/repository.py",
    "db/部署/runtime_config.py",
    "db/部署/paths.py",
    "sql/README.md",
    "sql/001_schema.sql",
    "sql/002_seed_meta.sql",
    "sql/003_seed_business.sql",
    "sql/relations.md",
    "scripts/init_all.py",
    "scripts/run_lookup.py",
    "scripts/self_check.py",
)


def split_field_keys(raw: Any) -> list[str]:
    """
    功能：把 FieldKeys 逗号串或列表拆成有序列表。
    业务含义：黄金/人确/对照三种写法归一。
    """
    if isinstance(raw, list):
        out: list[str] = []
        for item in raw:
            out.extend(split_field_keys(item))
        return out
    text = str(raw or "").strip()
    if not text:
        return []
    return [p.strip() for p in re.split(r"[,，]", text) if p.strip()]


def resolve_field_keys(
    *,
    adjudication: dict[str, Any] | None,
    draft: dict[str, Any] | None,
    samples: list[Any],
    compare: dict[str, Any] | None,
) -> list[str]:
    """
    功能：按落地文档决议 FieldKeys。
    顺序：R2/draft → sample.fieldKeys → compare.observed_field_keys。
    """
    adj = adjudication if isinstance(adjudication, dict) else {}
    dr = draft if isinstance(draft, dict) else {}
    keys = split_field_keys(adj.get("field_keys") or dr.get("field_keys") or [])
    if keys:
        return keys
    for sample in samples:
        if isinstance(sample, dict):
            keys = split_field_keys(sample.get("fieldKeys") or sample.get("FieldKeys") or "")
            if keys:
                return keys
    cmp = compare if isinstance(compare, dict) else {}
    observed = cmp.get("observed_field_keys") or []
    if isinstance(observed, list):
        for item in observed:
            keys = split_field_keys(item)
            if keys:
                return keys
    return []


def normalize_gold_row(sample: Any, field_keys: list[str]) -> dict[str, str] | None:
    """
    功能：把一条黄金样例收成 {FieldKey: 值}。
    依据：业务员列表实盘 `{raw, fieldKeys}`；单测 fixture `{FBillNo:…, fixture_row}`。
    业务含义：raw=dict / 嵌套 → None（不可规范化）；成交价 `{in,out}` 无 FieldKeys 对齐则 None。
    """
    if not isinstance(sample, dict):
        return None
    keys = list(field_keys)
    if "raw" in sample:
        raw_val = sample.get("raw")
        if isinstance(raw_val, dict):
            return None
        if isinstance(raw_val, list):
            if not keys:
                keys = split_field_keys(sample.get("fieldKeys") or sample.get("FieldKeys") or "")
            raw = list(raw_val or [])
            if not keys or len(keys) != len(raw):
                return None
            if not all(isinstance(x, (str, int, float, bool, type(None))) for x in raw):
                return None
            return {k: str(raw[i]) for i, k in enumerate(keys)}
        return None
    if keys:
        if "fixture_row" in sample or all(k in sample for k in keys):
            return {k: str(sample.get(k, "")) for k in keys}
    return None


def resolve_gold_align_policy() -> str:
    """
    功能：读 ARW_GOLD_ALIGN_POLICY；默认 soft；非法值回 soft。
    业务含义：soft=放宽门禁默认；strict=旧行为回滚。
    """
    raw = str(os.environ.get("ARW_GOLD_ALIGN_POLICY") or "soft").strip().lower()
    return "strict" if raw == "strict" else "soft"


def count_usable_gold_samples(samples: list[Any], field_keys: list[str]) -> int:
    """
    功能：统计可 normalize 的金样条数。
    业务含义：R3/R5 条数门只用可用行，脏 raw 不计。
    """
    return sum(1 for s in samples if normalize_gold_row(s, field_keys) is not None)


def rows_to_keyset(rows: list[dict[str, str]], field_keys: list[str]) -> set[tuple[str, ...]]:
    """功能：行字典 → 可比较元组集合（按 FieldKeys 顺序）。"""
    out: set[tuple[str, ...]] = set()
    for row in rows:
        out.add(tuple(str(row.get(k, "")) for k in field_keys))
    return out


def align_gold_to_eq(
    *,
    samples: list[Any],
    field_keys: list[str],
    eq_rows: list[dict[str, str]],
    required_min: int,
    policy: str | None = None,
) -> dict[str, Any]:
    """
    功能：可用黄金行须出现在 EQ/库结果集；脏行进 skipped_*。
    业务含义：soft 不把 unnormalizable/条数不足写入否决 reasons；strict 保持旧行为。
    上游：run_r5_code_and_live_verify。下游：live_verify.gold_align。
    """
    pol = (policy or resolve_gold_align_policy()).strip().lower()
    if pol not in {"soft", "strict"}:
        pol = "soft"
    expected: list[dict[str, str]] = []
    expected_sample_indices: list[int] = []
    reasons: list[str] = []
    skipped_indices: list[int] = []
    skipped_reasons: list[str] = []
    for i, sample in enumerate(samples):
        row = normalize_gold_row(sample, field_keys)
        if row is None:
            tag = f"gold_row_unnormalizable[{i}]"
            skipped_indices.append(i)
            skipped_reasons.append(tag)
            if pol == "strict":
                reasons.append(tag)
            continue
        expected.append(row)
        expected_sample_indices.append(i)
    usable_n = len(expected)
    if pol == "strict" and usable_n < required_min:
        reasons.append(f"aligned_gold<{required_min}: got {usable_n}")
    # soft：禁止写 aligned_gold< 进 reasons（条数上交 R5 决策）
    eq_set = rows_to_keyset(eq_rows, field_keys)
    missing: list[int] = []
    missing_sample_indices: list[int] = []
    for i, row in enumerate(expected):
        tup = tuple(str(row.get(k, "")) for k in field_keys)
        if tup not in eq_set:
            missing.append(i)
            missing_sample_indices.append(expected_sample_indices[i])
            reasons.append(f"gold_not_in_eq[{i}]")
    if pol == "strict":
        ok = not reasons and usable_n >= required_min
    else:
        ok = len(missing) == 0  # 允许 usable=0
    gold_align_hint = ""
    if missing or (pol == "strict" and reasons):
        gold_align_hint = "hard_fail"
    elif pol == "soft" and usable_n == 0:
        gold_align_hint = "skipped_or_library"
    elif usable_n >= required_min and not skipped_indices:
        gold_align_hint = "hard_pass"
    elif pol == "soft" and usable_n >= 1:
        gold_align_hint = "soft_pass"
    else:
        gold_align_hint = "hard_fail"
    return {
        "ok": ok,
        "gold_align": gold_align_hint,
        "expected": expected,
        "expected_count": usable_n,
        "eq_count": len(eq_rows),
        "missing_indices": missing,
        "missing_sample_indices": missing_sample_indices,
        "skipped_indices": skipped_indices,
        "skipped_reasons": skipped_reasons,
        "reasons": reasons,
        "usable_sample_count": usable_n,
        "policy": pol,
    }


def parse_eq_matrix(raw_rows: Any, field_keys: list[str]) -> list[dict[str, str]]:
    """功能：ExecuteBillQuery 二维数组 → 行字典列表。"""
    rows: list[dict[str, str]] = []
    if not isinstance(raw_rows, list):
        return rows
    for item in raw_rows:
        if isinstance(item, dict):
            rows.append({k: str(item.get(k, "")) for k in field_keys})
        elif isinstance(item, list):
            if len(item) < len(field_keys):
                continue
            rows.append({k: str(item[i]) for i, k in enumerate(field_keys)})
    return rows


def load_compare(evidence: Path, cap_path: Path) -> dict[str, Any] | None:
    """功能：读 R1/R3 compare.json。"""
    for path in (
        evidence / "gold" / "compare.json",
        cap_path / "R3" / "gold" / "compare.json",
        cap_path / "R1" / "gold" / "compare.json",
    ):
        if path.is_file():
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                return raw if isinstance(raw, dict) else None
            except (OSError, json.JSONDecodeError):
                return None
    return None


def build_fixture_json(
    *,
    rows: list[dict[str, str]],
    field_keys: list[str],
    source: str,
    eq_url: str | None = None,
    eq_status: int | None = None,
) -> str:
    """功能：平台注入给代码包 EQ 客户端的 JSON。"""
    matrix = [[row.get(k, "") for k in field_keys] for row in rows]
    payload = {
        "rows": matrix,
        "field_keys": field_keys,
        "source": source,
        "eq_url": eq_url,
        "eq_status": eq_status,
        "eq_row_count": len(matrix),
    }
    return json.dumps(payload, ensure_ascii=False)


def _sql_escape(text: str) -> str:
    """功能：SQL 单引号转义（种子渲染）。"""
    return text.replace("'", "''")


def _render_001_schema() -> str:
    """功能：叶包 DDL 真源（与设计文档 §5.3 一致）。"""
    return """-- R5 叶功能包 · 一键创表（SQLite）
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS cap_schema_version (
  version INTEGER PRIMARY KEY,
  applied_at TEXT NOT NULL DEFAULT (datetime('now')),
  note TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS cap_meta (
  capability_id TEXT PRIMARY KEY,
  form_id TEXT NOT NULL,
  title TEXT NOT NULL DEFAULT '',
  fidelity TEXT NOT NULL DEFAULT 'F1',
  status TEXT NOT NULL DEFAULT 'draft',
  entry TEXT NOT NULL DEFAULT 'index:run',
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS cap_endpoint (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  capability_id TEXT NOT NULL,
  kind TEXT NOT NULL,
  path TEXT NOT NULL,
  sort_order INTEGER NOT NULL DEFAULT 0,
  FOREIGN KEY (capability_id) REFERENCES cap_meta(capability_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS cap_field (
  capability_id TEXT NOT NULL,
  ordinal INTEGER NOT NULL,
  field_key TEXT NOT NULL,
  PRIMARY KEY (capability_id, ordinal),
  FOREIGN KEY (capability_id) REFERENCES cap_meta(capability_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS cap_biz_row (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  capability_id TEXT NOT NULL,
  source TEXT NOT NULL DEFAULT 'gold_seed',
  payload_json TEXT NOT NULL,
  UNIQUE (capability_id, payload_json),
  FOREIGN KEY (capability_id) REFERENCES cap_meta(capability_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS cap_invoke_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  capability_id TEXT NOT NULL,
  mode TEXT NOT NULL,
  ok INTEGER NOT NULL,
  row_count INTEGER NOT NULL DEFAULT 0,
  detail_json TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  FOREIGN KEY (capability_id) REFERENCES cap_meta(capability_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_biz_cap ON cap_biz_row(capability_id);
CREATE INDEX IF NOT EXISTS idx_log_cap ON cap_invoke_log(capability_id);
"""


def _render_002_seed_meta(
    *,
    capability_id: str,
    form_id: str,
    field_keys: list[str],
    eq_paths: list[str],
) -> str:
    """功能：渲染能力元数据 / 字段序 / 端点种子。"""
    lines = [
        "-- R5 叶功能包 · 元数据种子（幂等）",
        "PRAGMA foreign_keys = ON;",
        (
            f"INSERT OR REPLACE INTO cap_meta"
            f"(capability_id, form_id, title, fidelity, status, entry) VALUES ("
            f"'{_sql_escape(capability_id)}', '{_sql_escape(form_id)}', "
            f"'{_sql_escape(form_id)}', 'F1', 'package_ready', 'index:run');"
        ),
        f"DELETE FROM cap_endpoint WHERE capability_id = '{_sql_escape(capability_id)}';",
        f"DELETE FROM cap_field WHERE capability_id = '{_sql_escape(capability_id)}';",
    ]
    for i, path in enumerate(eq_paths):
        lines.append(
            "INSERT INTO cap_endpoint(capability_id, kind, path, sort_order) VALUES ("
            f"'{_sql_escape(capability_id)}', 'execute_bill_query', "
            f"'{_sql_escape(path)}', {i});"
        )
    for i, key in enumerate(field_keys):
        lines.append(
            "INSERT INTO cap_field(capability_id, ordinal, field_key) VALUES ("
            f"'{_sql_escape(capability_id)}', {i}, '{_sql_escape(key)}');"
        )
    lines.append(
        "INSERT OR IGNORE INTO cap_schema_version(version, note) VALUES (1, 'r5_independent_package');"
    )
    return "\n".join(lines) + "\n"


def _render_003_seed_business(
    *,
    capability_id: str,
    gold_rows: list[dict[str, str]],
) -> str:
    """功能：由黄金行渲染业务种子（INSERT OR IGNORE）。"""
    lines = [
        "-- R5 叶功能包 · 业务种子（来自叶黄金；幂等）",
        "PRAGMA foreign_keys = ON;",
    ]
    for row in gold_rows:
        payload = json.dumps(row, ensure_ascii=False, sort_keys=True)
        lines.append(
            "INSERT OR IGNORE INTO cap_biz_row(capability_id, source, payload_json) VALUES ("
            f"'{_sql_escape(capability_id)}', 'gold_seed', '{_sql_escape(payload)}');"
        )
    if not gold_rows:
        lines.append("-- （无黄金行可种子；init 后 local_db 将为空）")
    return "\n".join(lines) + "\n"


def run_package_init(code_dir: Path) -> dict[str, Any]:
    """
    功能：在代码包根执行 scripts/init_all.py（一键创表创业务）。
    上游：run_r5；下游：data/capability.sqlite。
    """
    script = code_dir / "scripts" / "init_all.py"
    if not script.is_file():
        return {"ok": False, "error": "init_all_missing", "returncode": -1}
    try:
        proc = subprocess.run(
            [sys.executable, str(script)],
            cwd=str(code_dir),
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "error": f"init_failed:{exc}", "returncode": -1}
    out = (proc.stdout or "") + (proc.stderr or "")
    return {
        "ok": proc.returncode == 0,
        "returncode": proc.returncode,
        "output": out[-2000:],
        "error": "" if proc.returncode == 0 else "init_all_nonzero",
    }


def count_biz_rows(code_dir: Path, capability_id: str) -> int:
    """功能：读叶库业务行数（审查/DoD）。"""
    db = code_dir / "data" / "capability.sqlite"
    if not db.is_file():
        return 0
    try:
        conn = sqlite3.connect(str(db))
        try:
            cur = conn.execute(
                "SELECT COUNT(*) FROM cap_biz_row WHERE capability_id=?",
                (capability_id,),
            )
            return int(cur.fetchone()[0])
        finally:
            conn.close()
    except sqlite3.Error:
        return 0


def assert_required_tree(code_dir: Path) -> list[str]:
    """功能：缺必备文件则返回缺失相对路径列表。"""
    missing: list[str] = []
    for rel in REQUIRED_RELPATHS:
        if not (code_dir / rel).is_file():
            missing.append(rel)
    return missing


def write_mvc_code_package(
    code_dir: Path,
    *,
    form_id: str,
    field_keys: list[str],
    capability_id: str,
    gold_rows: list[dict[str, str]] | None = None,
    ownership: dict[str, Any] | None = None,
    business_verb: str = "",
    banned_hints: list[str] | None = None,
) -> dict[str, Any] | None:
    """
    功能：写出独立可执行功能包全树（MVC + sql + scripts + CT）。
    业务含义：本地可 init；index.run；禁骨架 echo 冒充；CT 给人/AI 全量透视。
    返回：write_capability_ct 结果（含 integrity）；失败时仍尽量返回。
    """
    code_dir.mkdir(parents=True, exist_ok=True)
    keys_lit = json.dumps(field_keys, ensure_ascii=False)
    rows = list(gold_rows or [])
    eq_paths = [
        "/k3cloud/Kingdee.BOS.WebApi.ServicesStub.DynamicFormService.ExecuteBillQuery.common.kdsvc",
        "/k3cloud/Kingdee.BOS.ServiceFacade.ServicesStub.DynamicForm.DynamicFormService.ExecuteBillQuery.common.kdsvc",
    ]

    for rel in (
        "controller",
        "service",
        "model",
        "db",
        "db/业务",
        "db/部署",
        "sql",
        "scripts",
        "data",
    ):
        p = code_dir / rel
        p.mkdir(parents=True, exist_ok=True)
        if rel.startswith("db") or rel in {"controller", "service", "model"}:
            (p / "__init__.py").write_text(
                "# -*- coding: utf-8 -*\n\"\"\"包初始化。\"\"\"\n",
                encoding="utf-8",
            )

    (code_dir / "data" / ".gitkeep").write_text("", encoding="utf-8")

    (code_dir / "requirements.txt").write_text(
        "# R5 叶功能包依赖（本切片仅标准库；保留文件作安装门禁）\n"
        "# pip install -r requirements.txt\n",
        encoding="utf-8",
    )

    (code_dir / "db" / "部署" / "paths.py").write_text(
        '''# -*- coding: utf-8 -*-
"""路径解析：代码包根 / data / sql。"""
from __future__ import annotations

from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PACKAGE_ROOT / "data"
DB_PATH = DATA_DIR / "capability.sqlite"
SQL_DIR = PACKAGE_ROOT / "sql"
''',
        encoding="utf-8",
    )

    (code_dir / "db" / "部署" / "runtime_config.py").write_text(
        f'''# -*- coding: utf-8 -*-
"""部署侧运行时配置（不含密钥明文）。"""
from __future__ import annotations

FORM_ID = {form_id!r}
FIELD_KEYS = {keys_lit}
CAPABILITY_ID = {capability_id!r}
EQ_PATHS = {json.dumps(eq_paths, ensure_ascii=False)}
# 默认独立跑：local_db；平台核验会显式覆盖 ARW_EQ_MODE
DEFAULT_EQ_MODE = "local_db"
''',
        encoding="utf-8",
    )

    (code_dir / "db" / "业务" / "repository.py").write_text(
        '''# -*- coding: utf-8 -*-
"""
本地业务表访问（cap_biz_row）。

上游：execute_bill_query.local_db；下游：SQLite data/capability.sqlite。
"""
from __future__ import annotations

import json
import sqlite3
from typing import Any

from db.部署.paths import DB_PATH


def load_biz_rows(*, capability_id: str, limit: int = 50) -> list[dict[str, str]]:
    """
    功能：读取业务种子/镜像行。
    返回：list[dict]；库不存在则空列表。
    """
    if not DB_PATH.is_file():
        return []
    conn = sqlite3.connect(str(DB_PATH))
    try:
        cur = conn.execute(
            """
            SELECT payload_json FROM cap_biz_row
            WHERE capability_id=?
            ORDER BY id ASC
            LIMIT ?
            """,
            (capability_id, max(1, int(limit))),
        )
        out: list[dict[str, str]] = []
        for (payload,) in cur.fetchall():
            try:
                obj = json.loads(payload)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                out.append({str(k): str(v) for k, v in obj.items()})
        return out
    finally:
        conn.close()


def append_invoke_log(
    *,
    capability_id: str,
    mode: str,
    ok: bool,
    row_count: int,
    detail: dict[str, Any] | None = None,
) -> None:
    """功能：写入调用审计；库不存在则静默跳过。"""
    if not DB_PATH.is_file():
        return
    conn = sqlite3.connect(str(DB_PATH))
    try:
        conn.execute(
            """
            INSERT INTO cap_invoke_log(capability_id, mode, ok, row_count, detail_json)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                capability_id,
                mode,
                1 if ok else 0,
                int(row_count),
                json.dumps(detail or {}, ensure_ascii=False),
            ),
        )
        conn.commit()
    except sqlite3.Error:
        pass
    finally:
        conn.close()
''',
        encoding="utf-8",
    )

    (code_dir / "db" / "业务" / "execute_bill_query.py").write_text(
        '''# -*- coding: utf-8 -*-
"""
只读 ExecuteBillQuery 多端口门面。

模式（ARW_EQ_MODE，缺省=runtime_config.DEFAULT_EQ_MODE）：
  fixture      — 读 ARW_EQ_FIXTURE_JSON（单测/平台注入）
  local_db     — 读本包 cap_biz_row（一键 init 后可独立跑）
  http_session — 标准库 urllib 调真源（凭证仅环境变量，不落盘）
  cdp_bridge   — 与 fixture 同形状（平台 CDP 行注入后使用）
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Callable

from db.业务 import repository as repo
from db.部署 import runtime_config as cfg


def _mode() -> str:
    raw = (os.environ.get("ARW_EQ_MODE") or "").strip().lower()
    return raw or str(getattr(cfg, "DEFAULT_EQ_MODE", "local_db") or "local_db")


def _via_fixture(*, form_id: str, field_keys: list[str], limit: int, mode: str) -> dict[str, Any]:
    raw = os.environ.get("ARW_EQ_FIXTURE_JSON") or ""
    if not raw:
        return {"ok": False, "rows": [], "meta": {"mode": mode, "error": "eq_fixture_missing"}}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        return {
            "ok": False,
            "rows": [],
            "meta": {"mode": mode, "error": f"eq_fixture_bad_json:{exc}"},
        }
    if not isinstance(data, dict):
        return {"ok": False, "rows": [], "meta": {"mode": mode, "error": "eq_fixture_not_object"}}
    rows = data.get("rows") if isinstance(data.get("rows"), list) else []
    return {
        "ok": True,
        "rows": rows[: max(1, limit)] if limit else rows,
        "meta": {
            "mode": mode,
            "form_id": form_id,
            "field_keys": field_keys,
            "limit": limit,
            "source": str(data.get("source") or mode),
            "eq_url": data.get("eq_url"),
            "eq_status": data.get("eq_status"),
            "eq_row_count": data.get("eq_row_count", len(rows)),
        },
    }


def _via_local_db(*, form_id: str, field_keys: list[str], limit: int) -> dict[str, Any]:
    rows_dict = repo.load_biz_rows(capability_id=cfg.CAPABILITY_ID, limit=limit)
    if not rows_dict:
        return {
            "ok": False,
            "rows": [],
            "meta": {
                "mode": "local_db",
                "form_id": form_id,
                "error": "local_db_empty_or_uninitialized",
            },
        }
    matrix = [[r.get(k, "") for k in field_keys] for r in rows_dict]
    return {
        "ok": True,
        "rows": matrix,
        "meta": {
            "mode": "local_db",
            "form_id": form_id,
            "field_keys": field_keys,
            "limit": limit,
            "source": "cap_biz_row",
            "eq_row_count": len(matrix),
        },
    }


def _via_http_session(*, form_id: str, field_keys: list[str], limit: int) -> dict[str, Any]:
    base = (os.environ.get("ARW_EQ_BASE_URL") or "").strip().rstrip("/")
    cookie = (os.environ.get("ARW_EQ_COOKIE") or "").strip()
    if not base:
        return {
            "ok": False,
            "rows": [],
            "meta": {"mode": "http_session", "error": "http_session_base_url_missing"},
        }
    if not cookie:
        return {
            "ok": False,
            "rows": [],
            "meta": {"mode": "http_session", "error": "http_session_credentials_missing"},
        }
    path = (cfg.EQ_PATHS[0] if cfg.EQ_PATHS else "").strip()
    if not path.startswith("/"):
        path = "/" + path
    url = base + path
    body = json.dumps(
        {
            "data": {
                "FormId": form_id,
                "FieldKeys": ",".join(field_keys),
                "TopRowCount": 0,
                "Limit": max(1, int(limit)),
                "StartRow": 0,
            }
        },
        ensure_ascii=False,
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Cookie": cookie,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            text = resp.read().decode("utf-8", errors="replace")
            status = int(getattr(resp, "status", 200) or 200)
    except urllib.error.HTTPError as exc:
        return {
            "ok": False,
            "rows": [],
            "meta": {
                "mode": "http_session",
                "error": f"http_session_http_{exc.code}",
                "eq_url": url,
            },
        }
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return {
            "ok": False,
            "rows": [],
            "meta": {"mode": "http_session", "error": f"http_session_network:{exc}", "eq_url": url},
        }
    matrix: list[Any] = []
    try:
        parsed = json.loads(text) if text.strip() else None
        if isinstance(parsed, list):
            matrix = parsed
        elif isinstance(parsed, dict):
            for key in ("Result", "result", "data", "Data"):
                if isinstance(parsed.get(key), list):
                    matrix = parsed[key]
                    break
    except json.JSONDecodeError:
        return {
            "ok": False,
            "rows": [],
            "meta": {"mode": "http_session", "error": "http_session_bad_json", "eq_url": url},
        }
    return {
        "ok": True,
        "rows": matrix,
        "meta": {
            "mode": "http_session",
            "form_id": form_id,
            "field_keys": field_keys,
            "limit": limit,
            "source": "http_session",
            "eq_url": url,
            "eq_status": status,
            "eq_row_count": len(matrix) if isinstance(matrix, list) else 0,
        },
    }


_MODES: dict[str, Callable[..., dict[str, Any]]] = {
    "fixture": lambda **kw: _via_fixture(mode="fixture", **kw),
    "cdp_bridge": lambda **kw: _via_fixture(mode="cdp_bridge", **kw),
    "local_db": lambda **kw: _via_local_db(**kw),
    "http_session": lambda **kw: _via_http_session(**kw),
}


def execute_bill_query(*, form_id: str, field_keys: list[str], limit: int = 50) -> dict[str, Any]:
    """
    功能：按 mode 分流；返回 {ok, rows(list[list]|list[dict]), meta}。
    上游：service；下游：fixture / local_db / http_session。
    """
    mode = _mode()
    handler = _MODES.get(mode)
    if handler is None:
        return {
            "ok": False,
            "rows": [],
            "meta": {"mode": mode, "error": f"eq_mode_unknown:{mode}"},
        }
    result = handler(form_id=form_id, field_keys=field_keys, limit=limit)
    meta = result.get("meta") if isinstance(result.get("meta"), dict) else {}
    rows = result.get("rows") if isinstance(result.get("rows"), list) else []
    try:
        repo.append_invoke_log(
            capability_id=cfg.CAPABILITY_ID,
            mode=str(meta.get("mode") or mode),
            ok=bool(result.get("ok")),
            row_count=len(rows),
            detail={"error": meta.get("error"), "source": meta.get("source")},
        )
    except Exception:  # noqa: BLE001 — 审计失败不得阻断主路径
        pass
    return result
''',
        encoding="utf-8",
    )

    (code_dir / "model" / "query_models.py").write_text(
        '''# -*- coding: utf-8 -*-
"""查询入出参 DTO。"""
from __future__ import annotations

from typing import Any, TypedDict


class LookupInput(TypedDict, total=False):
    sample_index: int
    form_id: str
    sample: dict[str, Any]
    limit: int


class LookupOutput(TypedDict, total=False):
    ok: bool
    mode: str
    capability_id: str
    form_id: str
    field_keys: list[str]
    rows: list[dict[str, str]]
    eq_meta: dict[str, Any]
    error: str
''',
        encoding="utf-8",
    )

    (code_dir / "service" / "bill_query_service.py").write_text(
        f'''# -*- coding: utf-8 -*-
"""业务规则：调 EQ 门面并把行映射为字段字典。"""
from __future__ import annotations

from typing import Any

from db.业务 import execute_bill_query as eq_client
from db.部署 import runtime_config as cfg


def lookup_rows(inp: dict[str, Any] | None = None) -> dict[str, Any]:
    """
    功能：执行只读查询并结构化。
    上游：controller；下游：db/业务.execute_bill_query。
    """
    data = dict(inp or {{}})
    form_id = str(data.get("form_id") or cfg.FORM_ID).strip()
    field_keys = list(cfg.FIELD_KEYS)
    limit = int(data.get("limit") or 50)
    eq = eq_client.execute_bill_query(form_id=form_id, field_keys=field_keys, limit=limit)
    if not eq.get("ok"):
        return {{
            "ok": False,
            "mode": str((eq.get("meta") or {{}}).get("mode") or ""),
            "capability_id": cfg.CAPABILITY_ID,
            "form_id": form_id,
            "field_keys": field_keys,
            "rows": [],
            "eq_meta": eq.get("meta") or {{}},
            "error": str((eq.get("meta") or {{}}).get("error") or "eq_failed"),
        }}
    rows_out: list[dict[str, str]] = []
    for item in eq.get("rows") or []:
        if isinstance(item, dict):
            rows_out.append({{k: str(item.get(k, "")) for k in field_keys}})
        elif isinstance(item, list) and len(item) >= len(field_keys):
            rows_out.append({{k: str(item[i]) for i, k in enumerate(field_keys)}})
    return {{
        "ok": True,
        "mode": str((eq.get("meta") or {{}}).get("mode") or ""),
        "capability_id": cfg.CAPABILITY_ID,
        "form_id": form_id,
        "field_keys": field_keys,
        "rows": rows_out,
        "eq_meta": eq.get("meta") or {{}},
    }}
''',
        encoding="utf-8",
    )

    (code_dir / "controller" / "query_controller.py").write_text(
        '''# -*- coding: utf-8 -*-
"""入参校验与用例编排。"""
from __future__ import annotations

from typing import Any

from service import bill_query_service


def handle_lookup(inp: dict[str, Any] | None = None) -> dict[str, Any]:
    """
    功能：控制器入口 → service。
    上游：index.run；下游：bill_query_service.lookup_rows。
    """
    return bill_query_service.lookup_rows(inp)
''',
        encoding="utf-8",
    )

    (code_dir / "index.py").write_text(
        '''# -*- coding: utf-8 -*-
"""
模块主入口（调测 / 核验 / CLI 同源）。

用法：
  python scripts/init_all.py
  python -c "from index import run; print(run({'limit': 20}))"
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from controller.query_controller import handle_lookup


def run(inp: dict[str, Any] | None = None) -> dict[str, Any]:
    """功能：稳定对外入口。"""
    return handle_lookup(inp)


def lookup(inp: dict[str, Any] | None = None) -> dict[str, Any]:
    """功能：兼容旧核验名。"""
    return run(inp)


if __name__ == "__main__":
    import json

    print(json.dumps(run({}), ensure_ascii=False, indent=2))
''',
        encoding="utf-8",
    )

    (code_dir / "lookup.py").write_text(
        '''# -*- coding: utf-8 -*-
"""兼容薄封装：转调 index.run（保持平台 R5-C 动态 import 路径）。"""
from __future__ import annotations

from typing import Any

from index import run


def lookup(inp: dict[str, Any] | None = None) -> dict[str, Any]:
    return run(inp)
''',
        encoding="utf-8",
    )

    # --- sql ---
    (code_dir / "sql" / "001_schema.sql").write_text(_render_001_schema(), encoding="utf-8")
    (code_dir / "sql" / "002_seed_meta.sql").write_text(
        _render_002_seed_meta(
            capability_id=capability_id,
            form_id=form_id,
            field_keys=field_keys,
            eq_paths=eq_paths,
        ),
        encoding="utf-8",
    )
    (code_dir / "sql" / "003_seed_business.sql").write_text(
        _render_003_seed_business(capability_id=capability_id, gold_rows=rows),
        encoding="utf-8",
    )
    (code_dir / "sql" / "README.md").write_text(
        """# sql/ · 叶功能包库

- `001_schema.sql` — 六表 DDL
- `002_seed_meta.sql` — 能力/字段/端点
- `003_seed_business.sql` — 黄金业务种子
- `relations.md` — 表关系

一键：`python scripts/init_all.py`
""",
        encoding="utf-8",
    )
    (code_dir / "sql" / "relations.md").write_text(
        """# 表关系

```text
cap_meta (1) ──< (N) cap_endpoint
cap_meta (1) ──< (N) cap_field
cap_meta (1) ──< (N) cap_biz_row
cap_meta (1) ──< (N) cap_invoke_log
cap_schema_version （迁移版本）
```

外键均指向 `cap_meta.capability_id`（ON DELETE CASCADE）。
""",
        encoding="utf-8",
    )

    # --- scripts ---
    (code_dir / "scripts" / "init_all.py").write_text(
        '''# -*- coding: utf-8 -*-
"""
一键初始化：创库 + 按序执行 sql/*.sql + 打印行数。

用法（在代码包根）：python scripts/init_all.py
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = ROOT / "sql"
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "capability.sqlite"


def main() -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    scripts = sorted(SQL_DIR.glob("*.sql"))
    if not scripts:
        print("ERROR: no sql/*.sql", file=sys.stderr)
        return 2
    conn = sqlite3.connect(str(DB_PATH))
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        for path in scripts:
            sql = path.read_text(encoding="utf-8")
            conn.executescript(sql)
            print(f"applied {path.name}")
        conn.commit()
        tables = [
            "cap_meta",
            "cap_endpoint",
            "cap_field",
            "cap_biz_row",
            "cap_invoke_log",
            "cap_schema_version",
        ]
        for t in tables:
            n = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            print(f"count {t}={n}")
    finally:
        conn.close()
    print(f"OK db={DB_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
''',
        encoding="utf-8",
    )

    (code_dir / "scripts" / "run_lookup.py").write_text(
        '''# -*- coding: utf-8 -*-
"""CLI：python scripts/run_lookup.py '{"limit":20}'"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from index import run  # noqa: E402


def main() -> int:
    raw = sys.argv[1] if len(sys.argv) > 1 else "{}"
    try:
        inp = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError as exc:
        print(json.dumps({"ok": False, "error": f"bad_json:{exc}"}, ensure_ascii=False))
        return 2
    if not isinstance(inp, dict):
        print(json.dumps({"ok": False, "error": "input_not_object"}, ensure_ascii=False))
        return 2
    print(json.dumps(run(inp), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
''',
        encoding="utf-8",
    )

    (code_dir / "scripts" / "self_check.py").write_text(
        '''# -*- coding: utf-8 -*-
"""自检：local_db 出数且 field_keys 合同齐全。"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from db.部署 import runtime_config as cfg  # noqa: E402
from index import run  # noqa: E402


def main() -> int:
    os.environ["ARW_EQ_MODE"] = "local_db"
    os.environ.pop("ARW_EQ_FIXTURE_JSON", None)
    out = run({"limit": 50})
    keys = list(cfg.FIELD_KEYS)
    if not out.get("ok"):
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 1
    if keys and list(out.get("field_keys") or []) != keys:
        print("ERROR field_keys mismatch", file=sys.stderr)
        return 1
    rows = out.get("rows") or []
    if len(rows) < 1:
        print("ERROR no rows", file=sys.stderr)
        return 1
    for row in rows:
        if not isinstance(row, dict):
            print("ERROR row not dict", file=sys.stderr)
            return 1
        for k in keys:
            if k not in row:
                print(f"ERROR missing key {k}", file=sys.stderr)
                return 1
    print(json.dumps({"ok": True, "row_count": len(rows), "mode": out.get("mode")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
''',
        encoding="utf-8",
    )

    register = {
        "capability_id": capability_id,
        "form_id": form_id,
        "field_keys": field_keys,
        "entry": "index:run",
        "fidelity": "F1",
        "invoke": {"python": "index.py", "callable": "run"},
        "init": {"python": "scripts/init_all.py"},
        "self_check": {"python": "scripts/self_check.py"},
        "ct": "capability.ct.json",
        "do_not_use_when": [],
        "evidence_refs": ["../R1/", "../R3/", "../"],
        "status": "package_ready" if field_keys else "draft_skeleton",
    }
    (code_dir / "register.json").write_text(
        json.dumps(register, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    (code_dir / "readme.md").write_text(
        f"""# 代码包 · {capability_id}

## 本模块是什么

源系统只读查询能力（FormId=`{form_id}`）的**独立可执行**叶功能包。真源=本目录（非 pool/）。

## 一键初始化

```bash
python scripts/init_all.py
```

创表 + 写入元数据/黄金业务种子 → `data/capability.sqlite`。

## 怎么跑

```bash
pip install -r requirements.txt
python scripts/init_all.py
ARW_EQ_MODE=local_db python -c "from index import run; print(run({{'limit': 20}}))"
# 或
python scripts/run_lookup.py '{{"limit": 20}}'
python scripts/self_check.py
```

调测发现：读 `register.json` → `capability.ct.json` → `index:run`（平台 Agent/MCP 挂载属 R6）。

## 结构

- `index.py` / `lookup.py` / `register.json` / `capability.ct.json`
- `controller/` · `service/` · `model/`
- `db/业务/` — 多端口 EQ（fixture / local_db / http_session）
- `db/部署/` — 配置与路径
- `sql/` — DDL + 种子
- `scripts/` — init / CLI / self_check
- `data/` — 运行时库

FieldKeys：`{','.join(field_keys) or '（未决议）'}`
""",
        encoding="utf-8",
    )

    from app.features.projects.capability_ct import write_capability_ct

    own = ownership if isinstance(ownership, dict) else {}
    return write_capability_ct(
        code_dir,
        capability_id=capability_id,
        form_id=form_id,
        field_keys=field_keys,
        gold_rows=rows,
        ownership=own,
        business_verb=business_verb or str(own.get("business_verb") or ""),
        eq_paths=eq_paths,
        banned_hints=banned_hints,
    )
