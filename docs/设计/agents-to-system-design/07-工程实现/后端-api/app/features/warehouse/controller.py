"""
资料仓库 HTTP（只读观察 + 独立整仓打包）。

作用：/warehouse/* 观察入口；与 /prior/* 写路径隔离。
上游：前端 warehouseApi。
下游：warehouse.observe / sql_schema_export / bundle_export。
门禁：观察路由只读；bundle 仅生成临时 zip，禁止写源仓；sql-schema/export 为既有独立写能力。
"""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask

from app.features.warehouse import bundle_export, observe, sql_schema_export
from app.platform.deps import require_actor
from app.platform.errors import ArwError
from app.platform.http_util import from_arw, json_ok

router = APIRouter(
    prefix="/api/v1/projects/{project_id}/warehouse",
    tags=["warehouse"],
)


def _unlink_quiet(path: Path) -> None:
    """功能：下载完成后删除临时 zip。"""
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass


class WarehouseGithubFileBody(BaseModel):
    """总仓 GitHub 树点文件只读请求。"""

    owner: str = Field(..., min_length=1, description="仓主")
    repo: str = Field(..., min_length=1, description="仓名")
    path: str = Field(..., min_length=1, description="仓内相对路径")
    ref: str | None = Field(None, description="可选 commit/branch")


@router.get("/prior-library")
def warehouse_prior_library(project_id: str):
    """总仓：网络材料（library 已入库）目录。"""
    try:
        return json_ok(observe.prior_library_catalog(project_id))
    except ArwError as e:
        return from_arw(e)


@router.get("/prior-library/docs/{doc_id}")
def warehouse_prior_library_doc(project_id: str, doc_id: str):
    """总仓：网络材料单文档正文。"""
    try:
        return json_ok(observe.prior_library_doc(project_id, doc_id))
    except ArwError as e:
        return from_arw(e)


@router.get("/rule-docs")
def warehouse_rule_docs(project_id: str, rel: str | None = None):
    """总仓：规则文档目录（含文件夹；query rel 下钻）。"""
    try:
        return json_ok(observe.rule_docs_catalog(project_id, rel=rel))
    except ArwError as e:
        return from_arw(e)


@router.get("/rule-docs/content")
def warehouse_rule_doc_content(project_id: str, name: str):
    """总仓：规则文档正文（query: name）。"""
    try:
        return json_ok(observe.rule_doc_content(project_id, name))
    except ArwError as e:
        return from_arw(e)


@router.get("/supplement-docs")
def warehouse_supplement_docs(project_id: str, rel: str | None = None):
    """总仓：补充资料目录（含文件夹；query rel 下钻）。"""
    try:
        return json_ok(observe.supplement_docs_catalog(project_id, rel=rel))
    except ArwError as e:
        return from_arw(e)


@router.get("/supplement-docs/content")
def warehouse_supplement_doc_content(project_id: str, name: str):
    """总仓：补充资料正文（query: name）。"""
    try:
        return json_ok(observe.supplement_doc_content(project_id, name))
    except ArwError as e:
        return from_arw(e)


@router.post("/github/file")
def warehouse_github_file(project_id: str, body: WarehouseGithubFileBody):
    """总仓：GitHub 目录树点文件读内容（只读，不写盘）。"""
    try:
        return json_ok(
            observe.github_repo_file(
                project_id,
                owner=body.owner,
                repo=body.repo,
                path=body.path,
                ref=body.ref,
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.get("/sql-recognition")
def warehouse_sql_recognition(project_id: str):
    """总仓 SQL识库：抓取步默认两份素材清单。"""
    try:
        return json_ok(observe.sql_recognition_materials(project_id))
    except ArwError as e:
        return from_arw(e)


@router.get("/sql-recognition/materials/{material_id}")
def warehouse_sql_recognition_material(project_id: str, material_id: str):
    """总仓 SQL识库：单份素材预览正文。"""
    try:
        return json_ok(observe.sql_recognition_material(project_id, material_id))
    except ArwError as e:
        return from_arw(e)


@router.get("/sop-precheck")
def warehouse_sop_precheck(project_id: str):
    """总仓：SOP功能预核总览（映射 + 汇总壳 + 本项目已预核叶列表；不跑 Job）。"""
    try:
        return json_ok(observe.sop_precheck_materials(project_id))
    except ArwError as e:
        return from_arw(e)


@router.get("/sop-precheck/modules")
def warehouse_sop_precheck_modules(
    project_id: str,
    grade: str | None = None,
    q: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """总仓：预核二级导航 · 模块分页列表（只读 Meta）。"""
    try:
        return json_ok(
            observe.list_sop_precheck_modules(
                project_id, grade=grade, q=q, limit=limit, offset=offset
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.get("/sop-precheck/leaves")
def warehouse_sop_precheck_leaves(
    project_id: str,
    grade: str | None = None,
    q: str | None = None,
    module_id: str | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """总仓：预核二级导航 · 功能叶分页（建议带 module_id）。"""
    try:
        return json_ok(
            observe.list_sop_precheck_leaves(
                project_id,
                grade=grade,
                q=q,
                module_id=module_id,
                limit=limit,
                offset=offset,
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.get("/sop-precheck/leaves/{leaf_id}")
def warehouse_sop_precheck_leaf(project_id: str, leaf_id: str):
    """总仓：单叶预核真源 structure_json（只读）。"""
    try:
        return json_ok(observe.get_sop_precheck_leaf(project_id, leaf_id))
    except ArwError as e:
        return from_arw(e)


@router.get("/sop-precheck/materials/{material_id}")
def warehouse_sop_precheck_material(project_id: str, material_id: str):
    """总仓：汇总壳正文；或 material_id=叶 id 时读叶真源。"""
    try:
        return json_ok(observe.sop_precheck_material(project_id, material_id))
    except ArwError as e:
        return from_arw(e)


@router.get("/sql-schema")
def warehouse_sql_schema_list(project_id: str):
    """总仓：完整sql库表结构目录（只读）。"""
    try:
        return json_ok(sql_schema_export.list_schema_export(project_id))
    except ArwError as e:
        return from_arw(e)


@router.get("/sql-schema/content")
def warehouse_sql_schema_content(project_id: str, name: str):
    """总仓：读取已导出结构文件（query: name）。"""
    try:
        return json_ok(sql_schema_export.get_schema_file(project_id, name=name))
    except ArwError as e:
        return from_arw(e)


@router.post("/sql-schema/export")
def warehouse_sql_schema_export(project_id: str, actor: dict = Depends(require_actor)):
    """
    独立能力：导出全库表结构（无行数据）到项目组/{项目}/完整sql库表结构/。
    不触发抓取/预核；不改 prior。
    """
    try:
        return json_ok(
            sql_schema_export.export_full_schema(project_id, actor_id=actor["actor_id"])
        )
    except ArwError as e:
        return from_arw(e)


@router.get("/bundle/status")
def warehouse_bundle_status(project_id: str):
    """
    独立可复用：整仓是否有可打包资料（供 Fab 置灰与其它调用方）。
    不写盘；不依赖 resource_map。
    """
    try:
        return json_ok(bundle_export.bundle_status(project_id))
    except ArwError as e:
        return from_arw(e)


@router.get("/bundle/download")
def warehouse_bundle_download(project_id: str):
    """
    独立可复用：按仓面 Tab 中文层级打包整仓 zip。
    空仓拒绝；响应后删除临时文件。
    """
    try:
        tmp_path, filename, _count = bundle_export.build_bundle_zip(project_id)
    except ArwError as e:
        return from_arw(e)
    return FileResponse(
        path=str(tmp_path),
        media_type="application/zip",
        filename=filename,
        background=BackgroundTask(_unlink_quiet, tmp_path),
    )
