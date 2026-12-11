"""
测试夹具：隔离 Meta DB，避免污染开发库。
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _isolated_workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    ws = tmp_path / "workspace"
    ws.mkdir()
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(ws))
    # 重置 sqlite 模块级缓存路径依赖
    from app.platform import sqlite_meta

    sqlite_meta.init_schema()
    from app.platform.actors import seed_actors
    from app.features.agents_registry.service import seed_cursor

    seed_actors()
    seed_cursor()
    yield
