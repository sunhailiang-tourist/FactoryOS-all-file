#!/usr/bin/env python3
"""
深度复盘：逆向链路机读自检（不碰活库写、不真开浏览器）。

覆盖：REA 配置解析 → 无包取证(mock) → 自动绑定 → 核对 → 策略草稿条件。
失败退出非 0。
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)


def _ok(label: str) -> None:
    print(f"  OK  {label}")


def _fail(label: str, detail: str = "") -> None:
    print(f" FAIL {label}" + (f" · {detail}" if detail else ""))
    raise SystemExit(1)


def main() -> None:
    print("=== ARW 逆向链路深度自检 ===")
    with tempfile.TemporaryDirectory(prefix="arw-deep-rev-") as tmp:
        tmp_path = Path(tmp)
        ws = tmp_path / "ws"
        ws.mkdir()
        os.environ["ARW_WORKSPACE_ROOT"] = str(ws)
        os.environ["ARW_REA_ROOT"] = str(tmp_path / "rea")
        (tmp_path / "rea" / "har").mkdir(parents=True)

        from adapters.rea.local_config import resolve_rea_bin, save_rea_local
        from adapters.rea.capture_scenario import capture_form_scenario
        from adapters.rea import ensure_chain_pack, observe_har_calls
        from app.features.projects.reverse_jobs import _compare_chain

        # 1) 未配置 → 禁止取证
        save_rea_local({"rea_bin": "", "scenario_enabled": True})
        os.environ["PATH"] = str(tmp_path / "empty-bin")
        (tmp_path / "empty-bin").mkdir(exist_ok=True)
        # 堵住自动发现，模拟真的没有 rea/npx
        import adapters.rea.local_config as lc

        lc_which = lc.shutil.which
        lc.shutil.which = lambda _n: None
        lc._npm_global_rea = lambda: None  # type: ignore
        lc._ensure_npx_rea_shim = lambda: None  # type: ignore
        lc.discover_chrome = lambda: None  # type: ignore
        # 本机若已装 rea，仍须强制「无配置」：堵住 discover 与配置文件回读
        _orig_discover = lc.discover_rea_bin
        _orig_load = lc.load_rea_local
        lc.discover_rea_bin = lambda: (None, "none")  # type: ignore
        lc.load_rea_local = lambda: {"rea_bin": "", "scenario_enabled": True}  # type: ignore
        if resolve_rea_bin() is not None:
            _fail("resolve 无配置应为空", str(resolve_rea_bin()))
        os.environ.pop("ARW_REA_CAPTURE_MOCK_HAR", None)
        r = capture_form_scenario(
            verb="lookup_x",
            form_id="BD_Operator",
            web_url="http://example.com",
            web_user="u",
            web_password="p",
            har_dir=tmp_path / "rea" / "har",
        )
        # 无 rea 时可能先因缺 Chrome 停机（现场常见）；二者均视为「未取证成功」硬停
        if r.get("reason") not in (
            "rea_not_configured",
            "rea_install_needed",
            "chrome_missing",
            "chrome_or_cdp_required",
        ):
            _fail("无 REA/Chrome 应停机", str(r))
        _ok("无配置停机（提示安装或缺 Chrome）")
        # 恢复真实解析，供「配置优先」与 mock 取证使用
        lc.shutil.which = lc_which
        lc.discover_rea_bin = _orig_discover
        lc.load_rea_local = _orig_load

        # 2) 配置优先
        fake = tmp_path / "configured-rea"
        fake.write_text("#!/bin/sh\necho 1\n", encoding="utf-8")
        fake.chmod(0o755)
        path_rea = tmp_path / "empty-bin" / "rea"
        path_rea.write_text("#!/bin/sh\necho path\n", encoding="utf-8")
        path_rea.chmod(0o755)
        os.environ["PATH"] = str(tmp_path / "empty-bin")
        save_rea_local({"rea_bin": str(fake)})
        if resolve_rea_bin() != str(fake.resolve()):
            _fail("配置应优先于 PATH", str(resolve_rea_bin()))
        _ok("配置优先 PATH")

        # 3) mock 取证 → 绑定 → 核对
        har_src = tmp_path / "src.har"
        endpoint = "/k3cloud/DynamicFormService.ExecuteBillQuery.common.kdsvc"
        field_keys = "FNumber,FName"
        har_src.write_text(
            json.dumps(
                {
                    "log": {
                        "entries": [
                            {
                                "request": {
                                    "method": "POST",
                                    "url": f"http://host{endpoint}",
                                    "postData": {
                                        "text": json.dumps(
                                            {
                                                "data": {
                                                    "FormId": "BD_Operator",
                                                    "FieldKeys": field_keys,
                                                }
                                            }
                                        )
                                    },
                                }
                            }
                        ]
                    }
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        os.environ["ARW_REA_CAPTURE_MOCK_HAR"] = str(har_src)
        # 清掉旧 har 目录里可能的无关文件后只靠 mock 写入
        for p in (tmp_path / "rea" / "har").glob("*.har"):
            p.unlink()
        cap = capture_form_scenario(
            verb="lookup_bd_operator",
            form_id="BD_Operator",
            web_url="http://example.com",
            web_user="u",
            web_password="p",
            har_dir=tmp_path / "rea" / "har",
        )
        if not cap.get("ok"):
            _fail("mock 取证", str(cap))
        _ok(f"mock 取证 → {Path(cap['har']).name}")

        pack = ensure_chain_pack("lookup_bd_operator", form_id="BD_Operator", banned_form_ids=[])
        if pack is None:
            _fail("自动绑定应成功")
        observed = observe_har_calls(pack["har"])
        gold = json.loads(pack["gold"].read_text(encoding="utf-8"))
        compare = _compare_chain(observed, gold, list(pack["banned_form_ids"]))
        if not compare.get("ok"):
            _fail("核对应通过", str(compare))
        _ok("绑定+核对通过")

        # 4) 有包路径：二次 ensure 不重造
        pack2 = ensure_chain_pack("lookup_bd_operator", form_id="BD_Operator")
        if pack2 is None or pack2["har"] != pack["har"]:
            _fail("有包应复用清单")
        _ok("有包复用清单（旧路径）")

        # 5) FormId 错绑防护
        bad = ensure_chain_pack("lookup_other", form_id="NOT_THIS_FORM")
        if bad is not None:
            _fail("错 FormId 不应绑到别人的 HAR")
        _ok("错 FormId 不误绑")

        # 6) 整改指纹：drain 默认开、写默认关、挂钩存在
        from app.features.resource_map.drain_capture_queue import (
            allow_writes,
            drain_capture_queue,
            is_drain_enabled,
        )
        from app.features.resource_map.capture_plan import ensure_capture_plan

        os.environ.pop("ARW_CAPTURE_DRAIN", None)
        os.environ.pop("ARW_WEB_REA_ALLOW_WRITES", None)
        if not is_drain_enabled():
            _fail("drain 默认应开启")
        if allow_writes():
            _fail("写闸默认应关闭")
        _ok("drain 默认开 · 写闸默认关")

        leaf = tmp_path / "drain-leaf"
        leaf.mkdir()
        ledger = {
            "ops": [
                {
                    "op_id": oid,
                    "title": oid,
                    "next_action": "capture_scenario",
                    "has_binding": False,
                    "has_gold": False,
                    "clickable": {"text": oid},
                    "unit_status": "unknown",
                }
                for oid in ("View", "Query", "Save")
            ]
        }
        plan = ensure_capture_plan(leaf_dir=leaf, ledger=ledger, force_reset=True)
        calls: list[str] = []

        def _run_one(op_id: str, _plan: dict):
            calls.append(op_id)
            return {
                "ok": True,
                "per_op": {
                    "ok": True,
                    "gold": 2,
                    "bindings": 1,
                    "scenario_path": f"/scenarios/{op_id}/scenario.json",
                },
            }

        os.environ["ARW_CAPTURE_DRAIN"] = "1"
        os.environ["ARW_WEB_REA_ALLOW_WRITES"] = "0"
        rep = drain_capture_queue(leaf_dir=leaf, plan=plan, run_one_op=_run_one, gold_min=2)
        if int(rep.get("captured") or 0) < 2:
            _fail("drain 读类应捕获", str(rep))
        if "Save" in calls:
            _fail("未授权写类不应入队执行", str(calls))
        if int(rep.get("skipped") or 0) < 1:
            _fail("写类应 skipped=writes_not_authorized", str(rep))
        _ok("drain 读先写后 · 写闸跳过")

        rj = (ROOT / "app" / "features" / "projects" / "reverse_jobs.py").read_text(encoding="utf-8")
        if "drain_capture_queue(" not in rj or 'artifacts["capture_drain"]' not in rj:
            _fail("reverse_jobs 未挂钩 drain")
        _ok("reverse_jobs 已挂钩 capture_drain")

    print("=== 全部通过 ===")


if __name__ == "__main__":
    main()
