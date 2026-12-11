"""
工作区路径解析。

作用：统一 ARW_WORKSPACE_ROOT（默认 07-工程实现/工作区-workspace）。
关联：ADR-ARW-006 · 真逆向产物绝对强约束（2026-11-02 修订：插入固定层「系统模块」）。

绝对强约束（锁死）：
  工作区-workspace/
    项目组/                         ← 目录名写死，不可改
      {真实系统项目}/               ← 按真实系统生成（如 system_label）
        系统模块/                   ← 固定层写死；其下才是动态模块
          {模块}/
            {功能}/
              README.md
              注册文档.md           ← AI 注册入口
              先验/                 ← 叶级先验切片（资源图/印证包/假设；与 HTTP /prior 无关）
              R1/ … R6/             ← 各步产物；全量覆盖、只留一份
                R5/代码包/          ← 可执行真源（非 pool/）
        先验资料数据/               ← 先验资料台产出（跟项目走）
        系统规则文档/               ← 规则文档上传落点（跟项目走）
        连接配置/                   ← WebAPI/.env 连接配置（跟项目走；禁入库）
        补充资料/                   ← 补充资料上传落点（跟项目走；旁路，不进 library）

禁止：capabilities_repo 中间层；按 job_id 堆多份证据；双真源。
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

_DEFAULT = Path(__file__).resolve().parents[3] / "工作区-workspace"

# 锁死：顶层产物仓目录名（字面「项目组」，不是动态系统名）
PROJECT_GROUPS_DIRNAME = "项目组"
# 锁死：项目下功能叶固定层（字面「系统模块」）
SYSTEM_MODULES_DIRNAME = "系统模块"
# 锁死：项目级先验库 / 规则文档目录名
PRIOR_DATA_DIRNAME = "先验资料数据"
SYSTEM_RULES_DIRNAME = "系统规则文档"
# 锁死：项目级连接配置（WebAPI .env；与规则文档/先验库分离）
CONNECT_CONFIG_DIRNAME = "连接配置"
CONNECT_ENV_FILENAME = "connect.env"
# 锁死：项目级补充资料（人工旁路；与规则文档/先验库/辅助资料渠道夹分离）
SUPPLEMENT_DOCS_DIRNAME = "补充资料"
# 锁死：整库表结构导出落点（无业务行数据；与 catalog/先验库分离）
SQL_SCHEMA_DIRNAME = "完整sql库表结构"
REVERSE_STEPS = ("R1", "R2", "R3", "R4", "R5", "R6")

# —— 叶级先验切片落盘合同（通用；目录/文件名中文；与 HTTP /prior、前端 prior 模块无关）——
LEAF_PRIOR_DIRNAME = "先验"
LEAF_RESOURCE_MAP_DIRNAME = "资源图"
LEAF_CORROBORATION_DIRNAME = "印证包"
LEAF_RESOURCE_MAP_VERSION = "v1"  # 契约版本段（非业务名）
LEAF_CORROBORATION_FILENAME = "v1.json"  # 印证包契约版本文件
LEAF_PACK_FILENAME = "包.json"
LEAF_GAP_LEDGER_FILENAME = "缺口台账.json"
LEAF_CAPTURE_PLAN_FILENAME = "捕获计划.json"
LEAF_PROPOSALS_FILENAME = "提案.json"
LEAF_REPORT_FILENAME = "报告.json"
LEAF_HYPOTHESES_FILENAME = "假设.json"
LEAF_PROMOTION_LOG_FILENAME = "升格日志.jsonl"


def leaf_prior_dir(leaf_dir: Path) -> Path:
    """功能：叶根下「先验/」目录。"""
    return Path(leaf_dir) / LEAF_PRIOR_DIRNAME


def leaf_resource_map_v1_dir(leaf_dir: Path) -> Path:
    """功能：叶 先验/资源图/v1/ 产物目录。"""
    return leaf_prior_dir(leaf_dir) / LEAF_RESOURCE_MAP_DIRNAME / LEAF_RESOURCE_MAP_VERSION


def leaf_corroboration_pack_path(leaf_dir: Path) -> Path:
    """功能：叶 先验/印证包/v1.json。"""
    return leaf_prior_dir(leaf_dir) / LEAF_CORROBORATION_DIRNAME / LEAF_CORROBORATION_FILENAME


def leaf_hypotheses_path(leaf_dir: Path) -> Path:
    """功能：叶 先验/假设.json。"""
    return leaf_prior_dir(leaf_dir) / LEAF_HYPOTHESES_FILENAME


def leaf_promotion_log_path(leaf_dir: Path) -> Path:
    """功能：叶 先验/升格日志.jsonl。"""
    return leaf_prior_dir(leaf_dir) / LEAF_PROMOTION_LOG_FILENAME


def workspace_root() -> Path:
    """工作区根目录。"""
    env = os.environ.get("ARW_WORKSPACE_ROOT")
    root = Path(env) if env else _DEFAULT
    root.mkdir(parents=True, exist_ok=True)
    return root


def evidence_dir(evidence_id: str) -> Path:
    """通用证据落盘目录 evidence/{id}/（非单叶逆向；适配器旁路用）。"""
    d = workspace_root() / "evidence" / evidence_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def pool_dir(capability_id: str, version: str) -> Path:
    """功能包目录 pool/<id>/v<semver>/（构建缓存，非对外唯一真源）。"""
    d = workspace_root() / "pool" / capability_id / f"v{version}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def reports_dir() -> Path:
    d = workspace_root() / "reports"
    d.mkdir(parents=True, exist_ok=True)
    return d


def catalog_dir(project_id: str) -> Path:
    """项目功能目录/待命包根目录 catalog/{project_id}/。"""
    d = workspace_root() / "catalog" / project_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def standby_dir(project_id: str) -> Path:
    """待命叶数据包 catalog/{project_id}/standby/。"""
    d = catalog_dir(project_id) / "standby"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _fs_segment(name: str, fallback: str) -> str:
    """界面名 → 路径段：保留中文；去掉路径分隔与空白两端。"""
    raw = (name or "").strip()
    for ch in ("/", "\\", "\0", ":", "*", "?", '"', "<", ">", "|"):
        raw = raw.replace(ch, "_")
    raw = raw.strip(" .")
    return (raw[:96] if raw else fallback) or fallback


def project_groups_root() -> Path:
    """
    产物仓根：工作区/项目组/（目录名写死）。

    业务含义：单仓入口；其下为真实系统项目→系统模块→模块→功能。
    """
    d = workspace_root() / PROJECT_GROUPS_DIRNAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def ensure_project_scaffold(project_dir: Path) -> Path:
    """
    确保项目根下通用脚手架存在（不删已有内容）。

    固定子目录：系统模块 / 先验资料数据 / 系统规则文档 / 连接配置 / 补充资料 / 完整sql库表结构。
    """
    project_dir.mkdir(parents=True, exist_ok=True)
    for name in (
        SYSTEM_MODULES_DIRNAME,
        PRIOR_DATA_DIRNAME,
        SYSTEM_RULES_DIRNAME,
        CONNECT_CONFIG_DIRNAME,
        SUPPLEMENT_DOCS_DIRNAME,
        SQL_SCHEMA_DIRNAME,
    ):
        (project_dir / name).mkdir(parents=True, exist_ok=True)
    return project_dir


def capability_project_dir(*, project_name: str) -> Path:
    """真实系统项目目录：项目组/{项目}/（并确保通用脚手架）。"""
    d = project_groups_root() / _fs_segment(project_name, "project")
    return ensure_project_scaffold(d)


def system_modules_root(*, project_name: str) -> Path:
    """系统模块固定层：项目组/{项目}/系统模块/。"""
    d = capability_project_dir(project_name=project_name) / SYSTEM_MODULES_DIRNAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def prior_data_dir(*, project_name: str) -> Path:
    """先验资料数据：项目组/{项目}/先验资料数据/（跟项目走）。"""
    d = capability_project_dir(project_name=project_name) / PRIOR_DATA_DIRNAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def system_rules_dir(*, project_name: str) -> Path:
    """系统规则文档：项目组/{项目}/系统规则文档/（跟项目走）。"""
    d = capability_project_dir(project_name=project_name) / SYSTEM_RULES_DIRNAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def connect_config_dir(*, project_name: str) -> Path:
    """连接配置：项目组/{项目}/连接配置/（WebAPI .env；禁进先验库）。"""
    d = capability_project_dir(project_name=project_name) / CONNECT_CONFIG_DIRNAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def supplement_docs_dir(*, project_name: str) -> Path:
    """补充资料：项目组/{项目}/补充资料/（跟项目走；旁路，不进 library_index）。"""
    d = capability_project_dir(project_name=project_name) / SUPPLEMENT_DOCS_DIRNAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def sql_schema_dir(*, project_name: str) -> Path:
    """
    完整sql库表结构：项目组/{项目}/完整sql库表结构/。

    业务含义：只读导出的整库结构落点（无行数据）；与菜单抓取/先验库分槽。
    """
    d = capability_project_dir(project_name=project_name) / SQL_SCHEMA_DIRNAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def capability_module_dir(*, project_name: str, module_name: str) -> Path:
    """模块目录：项目组/{项目}/系统模块/{模块}/。"""
    d = system_modules_root(project_name=project_name) / _fs_segment(module_name, "module")
    d.mkdir(parents=True, exist_ok=True)
    return d


def capability_function_dir(
    *,
    project_name: str,
    module_name: str,
    function_name: str,
) -> Path:
    """
    功能叶：项目组/{真实系统项目}/系统模块/{模块}/{功能}/。

    含 README / 注册文档 / R1…R6（R5 下含代码包）。
    """
    d = (
        capability_module_dir(project_name=project_name, module_name=module_name)
        / _fs_segment(function_name, "function")
    )
    d.mkdir(parents=True, exist_ok=True)
    for step in REVERSE_STEPS:
        (d / step).mkdir(parents=True, exist_ok=True)
    (d / "R5" / "代码包").mkdir(parents=True, exist_ok=True)
    return d


def capability_leaf_relpath(
    *,
    project_name: str,
    module_name: str,
    function_name: str,
) -> str:
    """功能叶相对工作区 posix 路径（含固定层「系统模块」）。"""
    proj = _fs_segment(project_name, "project")
    mod = _fs_segment(module_name, "module")
    fn = _fs_segment(function_name, "function")
    return f"{PROJECT_GROUPS_DIRNAME}/{proj}/{SYSTEM_MODULES_DIRNAME}/{mod}/{fn}"


def capability_step_dir(
    *,
    project_name: str,
    module_name: str,
    function_name: str,
    step: str,
    reset: bool = False,
) -> Path:
    """
    功能叶下某一步目录（R1…R6）。

    reset=True：全量覆盖该步（删后重建）；保证磁盘只留一份。
    """
    step_name = (step or "").strip().upper()
    if step_name not in REVERSE_STEPS:
        raise ValueError(f"invalid reverse step: {step!r}; expect one of {REVERSE_STEPS}")
    fn = capability_function_dir(
        project_name=project_name,
        module_name=module_name,
        function_name=function_name,
    )
    d = fn / step_name
    if reset and d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True, exist_ok=True)
    if step_name == "R5":
        (d / "代码包").mkdir(parents=True, exist_ok=True)
    return d


def reset_function_reverse_steps(
    *,
    project_name: str,
    module_name: str,
    function_name: str,
) -> Path:
    """
    新开逆向：清空功能叶下 R1…R6 后重建（全量覆盖、只留一份）。

    返回功能叶路径。叶根 README/注册文档若存在不在此强制删除（由 R4 覆写）。
    """
    fn = capability_function_dir(
        project_name=project_name,
        module_name=module_name,
        function_name=function_name,
    )
    for step in REVERSE_STEPS:
        d = fn / step
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)
    (fn / "R5" / "代码包").mkdir(parents=True, exist_ok=True)
    return fn


def capability_code_dir(
    *,
    project_name: str,
    module_name: str,
    function_name: str,
) -> Path:
    """R5 代码包真源：…/{功能}/R5/代码包/。"""
    d = (
        capability_function_dir(
            project_name=project_name,
            module_name=module_name,
            function_name=function_name,
        )
        / "R5"
        / "代码包"
    )
    d.mkdir(parents=True, exist_ok=True)
    return d


def reverse_evidence_dir(
    *,
    project_name: str,
    module_name: str,
    function_name: str,
    job_id: str | None = None,
    reset: bool = True,
) -> Path:
    """
    R1 取证根（单份）：项目组/{项目}/系统模块/{模块}/{功能}/R1/

    job_id 仅作元数据兼容，不再进入路径（禁止多 job 堆目录）。
    默认 reset=True：每次生成覆盖 R1。
    """
    _ = job_id  # 刻意不入路径
    return capability_step_dir(
        project_name=project_name,
        module_name=module_name,
        function_name=function_name,
        step="R1",
        reset=reset,
    )
