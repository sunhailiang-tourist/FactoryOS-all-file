"""
能力图叶盘路径与原子写盘。

作用：统一「能力图」相对路径、脱敏、原子写；mkdir 受开关约束。
业务关联：FD-BU-CFM · 叶内中文直白命名。
上游：Compile / Align / Enrich / RefPack。
下游：browser_use/v1/能力图/*。
关联文档：browser-use叶级假说能力图与缺口补跑-功能开发技术文档-FD-v1.0-2026-11-13.md。
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from adapters.browser_use.config import artifact_v1_dir, cfm_mkdir_allowed
from adapters.browser_use.explore_brief import strip_secrets
from adapters.browser_use.paths import normalize_leaf_dir

# 直白中文：目录与文件名；schema_version 仍英文机读
CFM_REL = "能力图"
PRIOR_MAP_NAME = "真实层.json"
AI_SUGGESTIONS_NAME = "AI建议.json"
ENRICH_REPORT_NAME = "补足报告.json"
EXPLORE_REFERENCE_NAME = "摸路参考.json"
OBSERVED_MAP_NAME = "观察.json"
FUNCTION_MAP_NAME = "对齐结果.json"
GAP_SET_NAME = "缺口清单.json"
COMPILE_REPORT_NAME = "编译报告.json"
GAP_RUNS_DIR = "缺口补跑"
GAP_BATCH_NAME = "缺口补跑批次.json"
GAP_VERDICT_NAME = "缺口清单结案.json"

# 兼容旧中文名（假说能力图）只读迁移提示，不双写
_LEGACY_REL = "假说能力图"


class CfmMkdirDenied(RuntimeError):
    """叶内「能力图」目录尚未获创建授权。"""


def cfm_dir(leaf_dir: str | Path, *, create: bool = False) -> Path:
    """
    功能：返回叶盘 browser_use/v1/能力图 路径。

    业务含义：能力图产物根。
    """
    leaf = normalize_leaf_dir(leaf_dir)
    root = Path(leaf) / "browser_use" / "v1" / CFM_REL
    if create:
        ensure_cfm_dir(leaf)
    return root


def ensure_cfm_dir(leaf_dir: str | Path) -> Path:
    """
    功能：创建能力图/（及缺口补跑/）。

    业务含义：结构门禁；未授权抛 CfmMkdirDenied。
    """
    if not cfm_mkdir_allowed():
        raise CfmMkdirDenied(
            "未授权创建叶内 browser_use/v1/能力图/："
            "请设置 ARW_BU_CFM_ALLOW_MKDIR=1 或保持默认允许"
        )
    leaf = normalize_leaf_dir(leaf_dir)
    v1 = artifact_v1_dir(leaf)
    d = v1 / CFM_REL
    d.mkdir(parents=True, exist_ok=True)
    (d / GAP_RUNS_DIR).mkdir(parents=True, exist_ok=True)
    return d


def atomic_write_json(path: Path, doc: dict[str, Any]) -> Path:
    """功能：脱敏后原子写入 JSON。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    clean = strip_secrets(doc)
    if not isinstance(clean, dict):
        raise TypeError("atomic_write_json 仅接受 dict 根")
    payload = json.dumps(clean, ensure_ascii=False, indent=2)
    fd, tmp = tempfile.mkstemp(prefix=path.stem + "_", suffix=".json", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(payload)
        Path(tmp).replace(path)
    finally:
        p = Path(tmp)
        if p.exists():
            try:
                p.unlink()
            except OSError:
                pass
    return path


def read_json(path: Path) -> dict[str, Any] | None:
    """功能：读 JSON 对象；失败返回 None。"""
    if not path.is_file():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return raw if isinstance(raw, dict) else None


def load_prior_map(leaf_dir: str | Path) -> dict[str, Any] | None:
    """功能：读真实层.json（新路径优先，旧「假说能力图」回退只读）。"""
    leaf = normalize_leaf_dir(leaf_dir)
    doc = read_json(leaf / "browser_use" / "v1" / CFM_REL / PRIOR_MAP_NAME)
    if doc:
        return doc
    legacy = leaf / "browser_use" / "v1" / _LEGACY_REL / "真实层图谱.json"
    return read_json(legacy)
