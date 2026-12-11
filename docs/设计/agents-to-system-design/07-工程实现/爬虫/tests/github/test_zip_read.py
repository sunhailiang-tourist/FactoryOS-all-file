# -*- coding: utf-8 -*-
"""zip 内真实读文件。"""
from __future__ import annotations

import io
import zipfile
from pathlib import Path

from arw_github.fetch_bundle import read_file_from_bundle


def test_read_from_zip(tmp_path: Path):
    zpath = tmp_path / "_repo.zip"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("demo-repo-abc123/src/hello.py", b"print('hi')\n")
    zpath.write_bytes(buf.getvalue())
    (tmp_path / "_meta.json").write_text("{}", encoding="utf-8")

    out = read_file_from_bundle(bundle_dir=tmp_path, path="src/hello.py")
    assert out["ok"] is True
    assert out["source"] == "zip"
    assert "print" in out["content"]
