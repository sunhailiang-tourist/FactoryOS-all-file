"""
R5 独立功能包：必备树、一键 init、local_db、禁骨架、http 缺凭证不假绿。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from app.features.projects.r5_code_package import (
    REQUIRED_RELPATHS,
    assert_required_tree,
    count_biz_rows,
    run_package_init,
    write_mvc_code_package,
)


def test_write_mvc_has_full_tree_and_init_local_db():
    td = Path(tempfile.mkdtemp()) / "代码包"
    gold = [
        {"FNumber": "A001", "FName": "张三"},
        {"FNumber": "A002", "FName": "李四"},
    ]
    write_mvc_code_package(
        td,
        form_id="BD_OPERATOR",
        field_keys=["FNumber", "FName"],
        capability_id="arw.test.bd_operator.deadbeef",
        gold_rows=gold,
    )
    missing = assert_required_tree(td)
    assert missing == [], missing
    for rel in REQUIRED_RELPATHS:
        assert (td / rel).is_file(), rel

    init = run_package_init(td)
    assert init["ok"] is True, init
    assert count_biz_rows(td, "arw.test.bd_operator.deadbeef") == 2

    env = os.environ.copy()
    env["ARW_EQ_MODE"] = "local_db"
    env.pop("ARW_EQ_FIXTURE_JSON", None)
    proc = subprocess.run(
        [sys.executable, str(td / "scripts" / "self_check.py")],
        cwd=str(td),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    check = json.loads(proc.stdout)
    assert check["ok"] is True
    assert check["row_count"] >= 2


def test_http_session_missing_creds_not_fake_green():
    td = Path(tempfile.mkdtemp()) / "代码包"
    write_mvc_code_package(
        td,
        form_id="BD_OPERATOR",
        field_keys=["FNumber", "FName"],
        capability_id="arw.test.http.missing",
        gold_rows=[{"FNumber": "A001", "FName": "张三"}],
    )
    run_package_init(td)
    env = os.environ.copy()
    env["ARW_EQ_MODE"] = "http_session"
    env.pop("ARW_EQ_BASE_URL", None)
    env.pop("ARW_EQ_COOKIE", None)
    env.pop("ARW_EQ_FIXTURE_JSON", None)
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            "from index import run; import json; print(json.dumps(run({})))",
        ],
        cwd=str(td),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert out.get("ok") is False
    assert "http_session" in str(out.get("error") or out.get("eq_meta") or "")


def test_lookup_without_init_local_db_fails_clearly():
    td = Path(tempfile.mkdtemp()) / "代码包"
    write_mvc_code_package(
        td,
        form_id="BD_OPERATOR",
        field_keys=["FNumber", "FName"],
        capability_id="arw.test.noinit.x",
        gold_rows=[{"FNumber": "A001", "FName": "张三"}],
    )
    # 故意不 init
    env = os.environ.copy()
    env["ARW_EQ_MODE"] = "local_db"
    env.pop("ARW_EQ_FIXTURE_JSON", None)
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            "from index import run; import json; print(json.dumps(run({})))",
        ],
        cwd=str(td),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    out = json.loads(proc.stdout)
    assert out.get("ok") is False
    assert "local_db" in str(out.get("error") or "")
