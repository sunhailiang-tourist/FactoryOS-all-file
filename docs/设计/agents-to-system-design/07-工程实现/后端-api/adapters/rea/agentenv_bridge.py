# -*- coding: utf-8 -*-
"""
Web-REA · AgentEnv 桥（§13.E3）。

作用：有合格 response_body 才 environment-build/export；解析 withheld；失败不抛。
业务关联：FD-v1.2.2 §13.3；能力 ≤ 录制；关闸 ARW_WEB_REA_AGENTENV=0。
上游：web_orchestrate L5。
下游：R1/web_rea/v1/agentenv/** ；ledger next_action=recapture 提示。
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any


def _truthy_env(name: str, default: str = "1") -> bool:
    raw = str(os.environ.get(name, default) or default).strip().lower()
    return raw not in {"0", "false", "no", "off"}


def _run_rea(rea_bin: str, args: list[str], *, timeout: float) -> dict[str, Any]:
    cmd = [rea_bin, *args]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "reason": type(exc).__name__, "parsed": None, "stdout": "", "stderr": str(exc)}
    parsed = None
    text = (proc.stdout or "").strip()
    if text:
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            try:
                parsed = json.loads(text.split("\n", 1)[0])
            except json.JSONDecodeError:
                parsed = None
    return {
        "ok": proc.returncode == 0,
        "reason": "" if proc.returncode == 0 else f"exit:{proc.returncode}",
        "parsed": parsed,
        "stdout": (proc.stdout or "")[:100_000],
        "stderr": (proc.stderr or "")[:20_000],
    }


def _extract_withheld(parsed: Any) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if not isinstance(parsed, dict):
        return out
    for key in ("withheld_ops", "withheld", "unsupported_ops", "gaps"):
        val = parsed.get(key)
        if isinstance(val, list):
            for item in val:
                if isinstance(item, dict):
                    out.append(item)
                elif item:
                    out.append({"op": str(item), "reason": "withheld"})
    report = parsed.get("report") if isinstance(parsed.get("report"), dict) else {}
    for key in ("withheld_ops", "withheld"):
        val = report.get(key)
        if isinstance(val, list):
            for item in val:
                if isinstance(item, dict):
                    out.append(item)
                elif item:
                    out.append({"op": str(item), "reason": "withheld"})
    return out


def try_build_agentenv(
    *,
    rea_bin: str,
    capture_evidence_or_har: Path,
    out_dir: Path,
    has_response_body: bool,
) -> dict:
    """
    功能：has_response_body=False → skipped；否则 dry-run → build → export。
    失败不抛到主链。
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if not _truthy_env("ARW_WEB_REA_AGENTENV", "1"):
        report = {"ok": False, "skipped": True, "reason": "agentenv_skipped", "withheld_ops": [], "bundle_path": None}
        (out_dir / "agentenv_report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return report
    if not has_response_body:
        report = {
            "ok": False,
            "skipped": True,
            "reason": "missing_response_body",
            "withheld_ops": [],
            "bundle_path": None,
        }
        (out_dir / "agentenv_report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return report
    capture = Path(capture_evidence_or_har)
    if not capture.is_file():
        report = {
            "ok": False,
            "skipped": True,
            "reason": "no_capture_for_env",
            "withheld_ops": [],
            "bundle_path": None,
        }
        (out_dir / "agentenv_report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return report

    dry = _run_rea(rea_bin, ["environment-build", str(capture), "--dry-run", "--format", "json"], timeout=120)
    (out_dir / "environment-build.dry-run.json").write_text(
        json.dumps({"ok": dry.get("ok"), "reason": dry.get("reason"), "parsed": dry.get("parsed")}, ensure_ascii=False, indent=2)
        + "\n",
        encoding="utf-8",
    )
    withheld = _extract_withheld(dry.get("parsed"))
    if not dry.get("ok"):
        report = {
            "ok": False,
            "skipped": False,
            "reason": str(dry.get("reason") or "build_dry_failed"),
            "withheld_ops": withheld,
            "bundle_path": None,
        }
        (out_dir / "agentenv_report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return report

    bundle_path = out_dir / "bundle"
    if not bundle_path.exists():
        real = _run_rea(
            rea_bin,
            ["environment-build", str(capture), str(bundle_path), "--format", "json"],
            timeout=180,
        )
        withheld.extend(_extract_withheld(real.get("parsed")))
        (out_dir / "environment-build.json").write_text(
            json.dumps({"ok": real.get("ok"), "reason": real.get("reason")}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        if not real.get("ok"):
            report = {
                "ok": False,
                "skipped": False,
                "reason": str(real.get("reason") or "build_write_failed"),
                "withheld_ops": withheld,
                "bundle_path": None,
            }
            (out_dir / "agentenv_report.json").write_text(
                json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            return report

    exp_out = out_dir / "exported"
    if bundle_path.exists() and not exp_out.exists():
        exp = _run_rea(
            rea_bin,
            ["environment-export", str(bundle_path), str(exp_out), "--format", "json"],
            timeout=120,
        )
        (out_dir / "environment-export.json").write_text(
            json.dumps({"ok": exp.get("ok"), "reason": exp.get("reason")}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    report = {
        "ok": True,
        "skipped": False,
        "reason": "",
        "withheld_ops": withheld,
        "bundle_path": str(bundle_path) if bundle_path.exists() else None,
    }
    (out_dir / "agentenv_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return report


__all__ = ["try_build_agentenv"]
