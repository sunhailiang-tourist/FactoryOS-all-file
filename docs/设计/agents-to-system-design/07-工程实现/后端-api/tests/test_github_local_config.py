# -*- coding: utf-8 -*-
"""工作区 GitHub Token 配置。"""
from __future__ import annotations


def test_save_and_resolve_github_token(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path))
    from adapters.github.local_config import (
        load_github_public,
        resolve_github_token,
        save_github_local,
    )

    pub = save_github_local({"token": "ghp_abcdefghijklmnop", "note": "t"})
    assert pub["configured"] is True
    assert "ghp_" in pub["token_masked"]
    assert "mnop" in pub["token_masked"]
    assert resolve_github_token() == "ghp_abcdefghijklmnop"

    # 空 token 不覆盖
    save_github_local({"token": ""})
    assert resolve_github_token() == "ghp_abcdefghijklmnop"

    pub2 = load_github_public()
    assert pub2["configured"] is True
