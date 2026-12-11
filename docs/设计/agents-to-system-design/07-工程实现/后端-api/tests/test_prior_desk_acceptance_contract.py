# -*- coding: utf-8 -*-
"""
先验资料台 · 对照落地文档的验收合同单测（全量 · 禁抽检）。

真源：
- 架构落地-锁定-系统先验知识与规则升格最强策略.md §7.1 / §2.2 / §5
- 架构落地-优化步骤-先验资料台S0b-API库真写盘.md
- 架构落地-优化步骤-先验E2至E6一次可切.md

本文件断言「文档要求的行为」；失败 = 现网未过验收（不得改断言放水）。
"""
from __future__ import annotations

import inspect
import json
import re
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.features.projects import prior_agent_search, prior_inbox
from app.features.projects.prior_paths import prior_root_for_label
from app.main import app
from app.platform.sqlite_meta import connect, init_schema
from app.platform.workspace import PRIOR_DATA_DIRNAME, PROJECT_GROUPS_DIRNAME

ACTOR = {"X-Actor-Id": "actor_biz"}
LABEL = "先验验收系统"
ROOT = Path(__file__).resolve().parents[1]
FE_PRIOR = (
    Path(__file__).resolve().parents[2]
    / "前端-web"
    / "src"
    / "modules"
    / "projects"
)

# 锁定 §7.1.4 排除类（漏洞/攻击向不得进可批 secondary/core）
_EXPLOIT_RE = re.compile(
    r"rce|exploit|poc|memshell|webshell|unserialize|漏洞|木马",
    re.I,
)

# 锁定默认四渠道
_REQUIRED_CHANNELS = frozenset({"github", "gitee", "official", "openapi"})


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    for k in (
        "ARW_PRIOR_ENABLED",
        "ARW_PRIOR_LIBRARY",
        "ARW_PRIOR_AGENT_SEARCH",
        "ARW_PRIOR_SEARCH_FIXTURE",
        "ARW_PRIOR_R1_CONSUME",
        "ARW_PRIOR_CT_INJECT",
    ):
        monkeypatch.delenv(k, raising=False)
    init_schema()
    pid = str(uuid.uuid4())
    conn = connect()
    try:
        conn.execute(
            "INSERT INTO projects(id, name, system_label, map_status, probe_ok) VALUES(?,?,?,?,1)",
            (pid, "验收项目", LABEL, "draft"),
        )
        conn.commit()
    finally:
        conn.close()
    return {"pid": pid, "ws": tmp_path / "ws"}


def _flags_on(monkeypatch, *, search=False, fixture=False):
    monkeypatch.setenv("ARW_PRIOR_ENABLED", "1")
    monkeypatch.setenv("ARW_PRIOR_LIBRARY", "1")
    if search:
        monkeypatch.setenv("ARW_PRIOR_AGENT_SEARCH", "1")
    if fixture:
        monkeypatch.setenv("ARW_PRIOR_SEARCH_FIXTURE", "1")


# ---------- AC-ROUTE：17 路由存在 ----------


def test_ac_routes_all_registered():
    """AC-ROUTE-01：OpenAPI 挂齐落地蓝图全部 /prior 路由（Starlette path 与挂载前缀可能不一致）。"""
    paths = set(app.openapi().get("paths", {}))
    need = [
        "/api/v1/projects/{project_id}/prior/status",
        "/api/v1/projects/{project_id}/prior/library",
        "/api/v1/projects/{project_id}/prior/docs/{doc_id}",
        "/api/v1/projects/{project_id}/prior/upload",
        "/api/v1/projects/{project_id}/prior/folders",
        "/api/v1/projects/{project_id}/prior/folders/{folder_id}",
        "/api/v1/projects/{project_id}/prior/fetch-url",
        "/api/v1/projects/{project_id}/prior/search",
        "/api/v1/projects/{project_id}/prior/inbox",
        "/api/v1/projects/{project_id}/prior/inbox/{candidate_id}/approve",
        "/api/v1/projects/{project_id}/prior/inbox/{candidate_id}/reject",
        "/api/v1/projects/{project_id}/prior/structure/dry-run",
        "/api/v1/projects/{project_id}/prior/structure/apply",
        "/api/v1/projects/{project_id}/prior/dispatch",
        "/api/v1/projects/{project_id}/prior/hypotheses/{hypothesis_id}/promote",
    ]
    missing = [p for p in need if p not in paths]
    assert not missing, f"缺路由: {missing}"


# ---------- AC-FLAG：默认 off ----------


def test_ac_flag_default_off_status(env):
    """AC-FLAG-01：默认旗 off → status.enabled=false。"""
    with TestClient(app) as client:
        r = client.get(f"/api/v1/projects/{env['pid']}/prior/status")
        assert r.status_code == 200
        assert r.json()["data"]["enabled"] is False


def test_ac_flag_search_off_no_write(env, monkeypatch):
    """AC-FLAG-02：LIBRARY on 但 AGENT_SEARCH off → search enabled=false。"""
    _flags_on(monkeypatch, search=False)
    with TestClient(app) as client:
        r = client.post(
            f"/api/v1/projects/{env['pid']}/prior/search",
            headers=ACTOR,
            json={"keyword": "金蝶云星空"},
        )
        assert r.status_code == 200
        assert r.json()["data"].get("enabled") is False


# ---------- AC-PATH：落盘路径合同 ----------


def test_ac_path_prior_under_project_group(env, monkeypatch):
    """AC-PATH-01：先验根 = 项目组/{label}/先验资料数据。"""
    _flags_on(monkeypatch)
    with TestClient(app) as client:
        client.get(f"/api/v1/projects/{env['pid']}/prior/library")
    root = prior_root_for_label(LABEL, create=False)
    rel = root.relative_to(env["ws"]).as_posix()
    assert rel == f"{PROJECT_GROUPS_DIRNAME}/{LABEL}/{PRIOR_DATA_DIRNAME}"
    assert PRIOR_DATA_DIRNAME == "先验资料数据"


# ---------- AC-E1：库 CRUD 合同（抽核心断言，细节见 test_prior_library） ----------


def test_ac_e1_upload_tier_null_and_sha(env, monkeypatch):
    """AC-E1-01：upload 省略 tier → null；有 sha；人批写入。"""
    _flags_on(monkeypatch)
    with TestClient(app) as client:
        up = client.post(
            f"/api/v1/projects/{env['pid']}/prior/upload",
            headers=ACTOR,
            files={"file": ("x.md", b"# x\n", "text/markdown")},
            data={"folder": "笔记"},
        )
        assert up.status_code == 200
        doc = up.json()["data"]["doc"]
        assert doc["tier"] is None
        assert doc["content_sha256"]
        assert doc["approved"] is True


# ---------- AC-E6：渠道与三档硬合同（对照 §7.1 · 现网预期会暴露缺口） ----------


def test_ac_e6_source_has_noise_blacklist_classifier():
    """
    AC-E6-01：Agent 搜实现须含漏洞/攻击向黑名单分类（§7.1.4 噪声）。
    验收：源码中存在可执行的 exploit/rce 等过滤逻辑，而非仅注释。
    """
    src = Path(inspect.getfile(prior_agent_search)).read_text(encoding="utf-8")
    # 必须有实际过滤，而不是默认 secondary 灌入
    has_blacklist = bool(
        re.search(r"rce|exploit|memshell|webshell|unserialize", src, re.I)
    )
    # 分类器函数或明确 reject
    has_classifier = bool(
        re.search(r"def\s+_classify|kind\s*=\s*[\"']noise[\"']|BLACK|blacklist|噪声", src)
    )
    assert has_blacklist and has_classifier, (
        "§7.1.4 要求垃圾/攻击向→noise；prior_agent_search 未见无黑名单+分类器实现"
    )


def test_ac_e6_github_must_not_default_all_secondary_approvable():
    """
    AC-E6-02：实现侧必须提供 classify；RCE 仓 → noise/丢弃（§7.1.1/4）。
    无 classify = 验收失败（不得用测试侧假分类冒充已实现）。
    """
    raw = {
        "id": "bad1",
        "title": "Sweelg/Kingdee-erp-Unserialize-RCE",
        "url": "https://github.com/Sweelg/Kingdee-erp-Unserialize-RCE",
        "domain": "github.com",
        "kind": "sdk",
        "tier": "secondary",
        "channel": "github",
        "summary": "POC&&EXP",
    }
    fn = getattr(prior_agent_search, "classify_candidate", None) or getattr(
        prior_agent_search, "_classify_candidate", None
    )
    assert callable(fn), (
        "prior_agent_search 缺少 classify_candidate/_classify_candidate，无法执行 §7.1.4 硬分类"
    )
    classified = fn(raw)
    assert classified is None or classified.get("kind") == "noise" or (
        classified.get("tier") == "aux" and classified.get("approvable") is False
    ), f"攻击向仓库分类结果不合约定: {classified}"


def test_ac_e6_normalize_currently_allows_exploit_as_secondary():
    """
    AC-E6-03（缺口探针）：记录现 normalize 对 RCE 仓的真实行为。
    期望文档：noise；若 normalize 仍返回 secondary → 验收失败。
    """
    raw = {
        "id": "bad2",
        "title": "bcvgh/Kingdee_erp_MemShell",
        "url": "https://github.com/bcvgh/Kingdee_erp_MemShell",
        "kind": "sdk",
        "tier": "secondary",
        "channel": "github",
        "summary": "memshell",
    }
    n = prior_inbox.normalize_candidate(raw)
    # 文档期望：不得作为可批项
    assert n is None or n.get("kind") == "noise" or n.get("approvable") is False, (
        f"MemShell 仍被 normalize 为可批项: {n}"
    )


def test_ac_e6_github_query_not_overbroad():
    """
    AC-E6-04：GitHub query 不得仅用宽 OR 灌仓（对照源码字面）。
    文档：按渠道专用检索；禁止关键词+API OR SDK 打天下。
    """
    src = Path(inspect.getfile(prior_agent_search)).read_text(encoding="utf-8")
    # 现网坏味道：API OR openapi OR SDK
    overbroad = "API OR openapi OR SDK" in src
    assert not overbroad, (
        "发现过宽 GitHub query「API OR openapi OR SDK」，违反 §7.1 渠道专用/价值过滤"
    )


def test_ac_e6_openapi_must_not_force_core_on_github_fallback():
    """
    AC-E6-05：OpenAPI 渠道失败降级不得把杂仓强标 core。
    """
    src = Path(inspect.getfile(prior_agent_search)).read_text(encoding="utf-8")
    # 查找降级块是否无条件标 core
    # 合同：降级复用 github 结果时禁止 r['tier']='core' 一刀切
    bad = bool(
        re.search(
            r"_search_github\(f?\"\{keyword\} openapi\"\).*r\[\"tier\"\]\s*=\s*\"core\"",
            src,
            re.S,
        )
    ) or (
        'r["tier"] = "core"' in src
        and "_search_github(f\"{keyword} openapi\")" in src
    )
    assert not bad, "OpenAPI 降级把 GitHub 仓强标 core，违反 §7.1.4 core=官方API/OpenAPI 文档"


def test_ac_e6_fixture_search_channels_and_tiers(env, monkeypatch):
    """AC-E6-06：夹具搜须产出含 core/secondary，且 noise 被丢弃。"""
    _flags_on(monkeypatch, search=True, fixture=True)
    with TestClient(app) as client:
        r = client.post(
            f"/api/v1/projects/{env['pid']}/prior/search",
            headers=ACTOR,
            json={"keyword": "金蝶云星空"},
        )
        data = r.json()["data"]
        assert data["enabled"] is True and data["ok"] is True
        tiers = {c["tier"] for c in data["candidates"]}
        assert "core" in tiers
        assert all(c.get("kind") != "noise" for c in data["candidates"])
        assert data["dropped"] >= 1


# ---------- AC-FE：入库前预览不得在 live 路径用 mock 模板 ----------


def test_ac_fe_preview_not_hardwired_mock_only():
    """
    AC-FE-01：PriorDesk 预览不得在 live 时只能走 mockFetchToDoc（§7.2 入库前可全文预览=真抓）。
    """
    page = (FE_PRIOR / "pages" / "PriorDeskPage.tsx").read_text(encoding="utf-8")
    # 坏味道：previewBase = mockFetchToDoc(...) 无 live 分支接 fetch-url
    has_mock_preview = "mockFetchToDoc(previewCand" in page or 'mockFetchToDoc(previewCand' in page
    has_fetch_preview = (
        "fetch-url" in page
        or "fetchUrl" in page
        or "runPriorFetch" in page
        or "preview_body" in page
        or "body_excerpt" in page
    )
    assert not (has_mock_preview and not has_fetch_preview), (
        "入库前预览仍硬绑 mockFetchToDoc，且无 fetch-url/真正文接线 → 违反「可全文预览=真抓」"
    )


def test_ac_fe_mock_disclaimer_exists_in_fixture():
    """AC-FE-02：确认 fixture 仍含 mock 免责文案（回归探针 · 证明 UI 假正文来源）。"""
    fx = (FE_PRIOR / "prior" / "fixtureData.ts").read_text(encoding="utf-8")
    assert "mock 转换" in fx
    assert "游泳池" in fx


# ---------- AC-DISK：工作区已有 inbox 实盘抽检（若存在则全检） ----------


def test_ac_disk_kingdee_inbox_no_exploit_as_secondary():
    """
    AC-DISK-01：若工作区已有金蝶先验 inbox，则全量检查不得有 exploit 类 secondary。
    禁抽检：对文件内全部条目断言。
    """
    cand = (
        Path(__file__).resolve().parents[2]
        / "工作区-workspace"
        / "项目组"
        / "金蝶云星空"
        / "先验资料数据"
        / "inbox"
        / "candidates.json"
    )
    if not cand.is_file():
        pytest.skip("无金蝶 inbox 实盘，跳过")
    rows = json.loads(cand.read_text(encoding="utf-8"))
    assert isinstance(rows, list)
    bad = []
    for c in rows:
        if not isinstance(c, dict):
            continue
        blob = f"{c.get('title')} {c.get('summary')} {c.get('url')}"
        if _EXPLOIT_RE.search(blob or "") and c.get("tier") in {"core", "secondary"}:
            if c.get("kind") != "noise":
                bad.append(c.get("title") or c.get("url"))
    assert not bad, f"实盘 inbox 含攻击向却标 core/secondary: {bad}"
