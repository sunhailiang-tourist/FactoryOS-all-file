# -*- coding: utf-8 -*-
"""
resource_map · 项目资料预处理总线入口。

作用：ensure_leaf_resource_map 唯一编排；Agent 粗提议 → Map 升格 → pack 软挂。
业务关联：策略 v0.4；任意项目自带；关闸 ≡ 未挂载。
上游：reverse_jobs.run_leaf_reverse_pipeline。
下游：Web-REA M1 / units M3；叶 先验/资源图/v1 产物。
关联文档：FD-v0.4.4；策略附录 L。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.features.resource_map import (
    autofill as autofill_mod,
    config,
    identity,
    inject,
    pack as pack_mod,
    promote,
    proposer,
    reasons,
)
from app.platform.workspace import capability_project_dir


def ensure_leaf_resource_map(
    *,
    project_id: str,
    actor_id: str,
    node: dict,
    leaf_dir: Path,
    path_names: dict,
) -> dict:
    """
    功能：叶级资料预处理总线编排（永不 raise 到调用方）。
    业务含义：软失败记 reasons；fingerprint 未变则早停；返回 op_manifest_patch 供 M1。
    返回：ok/skipped/paths/coverage/autofill/promote_stats/reasons/op_manifest_patch/...
    """
    try:
        if not config.is_resource_map_enabled(project_id):
            return {
                "ok": True,
                "skipped": True,
                "reason": reasons.RESOURCE_MAP_DISABLED,
                "reasons": [reasons.RESOURCE_MAP_DISABLED],
            }

        project_name = str((path_names or {}).get("project_name") or "").strip()
        if not project_name:
            return {
                "ok": False,
                "reasons": [reasons.RESOURCE_MAP_ERROR],
                "error": "missing_project_name",
            }

        project_root = capability_project_dir(project_name=project_name)
        leaf_dir = Path(leaf_dir)
        object_keys = identity.extract_object_keys(node if isinstance(node, dict) else {}, leaf_dir)
        out_dir = pack_mod.out_dir_for_leaf(leaf_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        from app.platform.workspace import (
            LEAF_PACK_FILENAME,
            LEAF_PROPOSALS_FILENAME,
            LEAF_REPORT_FILENAME,
        )

        proposals_path = out_dir / LEAF_PROPOSALS_FILENAME
        pack_path = out_dir / LEAF_PACK_FILENAME
        report_path = out_dir / LEAF_REPORT_FILENAME

        fp_new = pack_mod.compute_source_fingerprint(object_keys=object_keys, project_root=project_root)
        if report_path.is_file() and pack_path.is_file() and proposals_path.is_file():
            try:
                old_report = json.loads(report_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                old_report = {}
            if isinstance(old_report, dict) and old_report.get("source_fingerprint") == fp_new:
                try:
                    old_pack = json.loads(pack_path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    old_pack = {}
                patch = inject.build_op_manifest_patch(
                    (old_pack or {}).get("op_hints") if isinstance(old_pack, dict) else []
                )
                return {
                    "ok": True,
                    "skipped": True,
                    "reason": reasons.FINGERPRINT_UNCHANGED,
                    "proposals_path": str(proposals_path),
                    "pack_path": str(pack_path),
                    "report_path": str(report_path),
                    "coverage": (old_pack or {}).get("coverage") if isinstance(old_pack, dict) else {},
                    "op_manifest_patch": patch,
                    "pack": old_pack if isinstance(old_pack, dict) else {},
                    "reasons": [reasons.FINGERPRINT_UNCHANGED],
                }

        autofill_steps: list[dict[str, Any]] = []
        if config.is_autofill_enabled(project_id):
            autofill_steps = autofill_mod.run_autofill(
                project_id=project_id,
                actor_id=actor_id or "system",
                project_root=project_root,
                object_keys=object_keys,
                enabled=True,
            )
            # 补料可能改仓：重算输入指纹
            fp_new = pack_mod.compute_source_fingerprint(object_keys=object_keys, project_root=project_root)

        proposals = proposer.run_proposer(
            project_id=project_id,
            project_root=project_root,
            leaf_dir=leaf_dir,
            object_keys=object_keys,
            enable_llm=config.is_llm_proposer_enabled(project_id),
        )
        proposals_doc = {
            "schema": "arw.resource_map.proposals.v1",
            "project_id": project_id,
            "leaf_dir": str(leaf_dir),
            "object_keys": object_keys,
            "updated_at": pack_mod.build_report(
                fingerprint=fp_new,
                autofill=[],
                promoted=[],
                contradictions=[],
                coverage={},
            )["updated_at"],
            "proposals": proposals,
        }
        pack_mod.atomic_write_json(proposals_path, proposals_doc)

        existing_pack = None
        if pack_path.is_file():
            try:
                existing_pack = json.loads(pack_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                existing_pack = None

        promoted, contradictions = promote.promote_proposals(
            project_root=project_root,
            object_keys=object_keys,
            proposals=proposals,
            existing_pack=existing_pack if isinstance(existing_pack, dict) else None,
        )
        leaf_meta = {
            "node_id": str((node or {}).get("id") or ""),
            "object_keys": object_keys,
            "display_name": str(
                (path_names or {}).get("function_name")
                or (node or {}).get("name")
                or ""
            ),
        }
        pack_obj = pack_mod.build_pack(
            project_id=project_id,
            leaf=leaf_meta,
            promoted=promoted,
            project_root=project_root,
        )
        report_obj = pack_mod.build_report(
            fingerprint=fp_new,
            autofill=autofill_steps,
            promoted=promoted,
            contradictions=contradictions,
            coverage=pack_obj.get("coverage") or {},
            extra_reasons=list(pack_obj.get("reasons") or []),
        )
        pack_mod.atomic_write_json(pack_path, pack_obj)
        pack_mod.atomic_write_json(report_path, report_obj)

        patch = inject.build_op_manifest_patch(pack_obj.get("op_hints") or [])
        out: dict[str, Any] = {
            "ok": True,
            "skipped": False,
            "proposals_path": str(proposals_path),
            "pack_path": str(pack_path),
            "report_path": str(report_path),
            "coverage": pack_obj.get("coverage") or {},
            "autofill": autofill_steps,
            "promote_stats": report_obj.get("promote_stats") or {},
            "reasons": report_obj.get("reasons") or [],
            "op_manifest_patch": patch,
            "pack": pack_obj,
            "object_keys": object_keys,
        }
        # FD-CORR A4 次路径：有 object_keys/form 时可先刷 Pack（软失败；R1 后再刷 titles）
        try:
            from app.features.resource_map.corroboration_pack import build_corroboration_pack

            corr = build_corroboration_pack(
                project_dir=project_root,
                leaf_dir=Path(leaf_dir),
                object_keys=object_keys if isinstance(object_keys, dict) else {},
                form_id=str((object_keys or {}).get("form_id") or ""),
                titles=[],
            )
            if isinstance(corr, dict):
                out["corroboration_path"] = (
                    "skipped" if corr.get("skipped") else str(corr.get("path") or "")
                )
        except Exception:  # noqa: BLE001
            pass
        return out
    except Exception as exc:  # noqa: BLE001 — 永不打穿 R1
        return {
            "ok": False,
            "reasons": [type(exc).__name__],
            "error": str(exc)[:200],
        }


__all__ = ["ensure_leaf_resource_map"]
