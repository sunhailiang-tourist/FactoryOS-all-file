"""
projects HTTP 路由（仅校验/委托）。

作用：项目双验通 · 地图 HITL · 按叶开拆 API · 先验资料台 /prior/*（旁路）。
关联：产品设计-V1-项目地图HITL.md · 架构落地-优化步骤-先验资料台S0b-API库真写盘.md。
门禁：prior 路由默认关旗；不改既有路由语义；不委托 reverse_jobs。
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, File, Form, UploadFile
from pydantic import BaseModel, Field

from app.features.projects import (
    prior_agent_search,
    prior_connect,
    prior_crawler_gate,
    prior_github_adapter,
    prior_inbox,
    prior_library,
    prior_reconcile,
    prior_rule_docs,
    prior_structure,
    prior_supplement_docs,
    service,
)
from app.features.projects.prior_schemas import (
    PriorApproveBody,
    PriorConfirmOfficialBody,
    PriorDispatchBody,
    PriorDocPatch,
    PriorFetchUrlBody,
    PriorFolderCreate,
    PriorGithubFileBody,
    PriorManualAddBody,
    PriorPreviewCacheSaveBody,
    PriorPromoteBody,
    PriorRejectBody,
    PriorSearchBody,
)
from app.platform.deps import require_actor
from app.platform.errors import ArwError
from app.platform.http_util import from_arw, json_ok

router = APIRouter(prefix="/api/v1/projects", tags=["projects"])


class ProjectCreate(BaseModel):
    name: str = Field(description="项目名称")
    system_label: str = Field(description="系统显示名，如 目标ERP产品名")
    web_url: str
    web_user: str
    web_password: str
    sql_host: str
    sql_port: int = 1433
    sql_user: str
    sql_password: str
    sql_database: str = "master"
    skip_live_sql: bool = Field(
        default=False,
        description="仅单测/离线：SQL 不做真连，只校验字段+写禁",
    )


class NodePatch(BaseModel):
    name: str | None = None
    parent_id: str | None = None
    status: str | None = None
    closed_loop: bool | None = None
    verb: str | None = None
    inputs: dict[str, Any] | None = None
    outputs: dict[str, Any] | None = None
    confuse_with: str | None = None
    gold_samples: list[dict[str, Any]] | None = None


class ProbeBody(BaseModel):
    limit: int = Field(default=200, ge=1, le=2000)


class StructurePrecheckBody(BaseModel):
    """L1 结构预核请求体；可缩小到模块或单功能叶（二者互斥）。"""

    module_id: str | None = Field(
        default=None,
        description="可选：仅预核指定模块下功能叶（同 SQL 判定，其它模块不动）",
    )
    function_id: str | None = Field(
        default=None,
        description="可选：仅预核指定功能叶（同 SQL 判定，不降精准）",
    )


@router.post("")
def create_project(body: ProjectCreate, actor: dict = Depends(require_actor)):
    try:
        row = service.create_project(
            name=body.name,
            system_label=body.system_label,
            web_url=body.web_url,
            web_user=body.web_user,
            web_password=body.web_password,
            sql_host=body.sql_host,
            sql_port=body.sql_port,
            sql_user=body.sql_user,
            sql_password=body.sql_password,
            sql_database=body.sql_database,
            actor_id=actor["actor_id"],
            skip_live_sql=body.skip_live_sql,
        )
        return json_ok(row)
    except ArwError as e:
        return from_arw(e)


@router.get("")
def list_projects():
    try:
        return json_ok(service.list_projects())
    except ArwError as e:
        return from_arw(e)


@router.post("/purge-unready")
def purge_unready(actor: dict = Depends(require_actor)):
    try:
        return json_ok(service.purge_unready_projects(actor["actor_id"]))
    except ArwError as e:
        return from_arw(e)


@router.get("/jobs/{job_id}")
def get_job(job_id: str):
    try:
        return json_ok(service.get_reverse_job(job_id))
    except ArwError as e:
        return from_arw(e)


@router.post("/jobs/{job_id}/adjudicate")
def adjudicate_job(job_id: str, body: dict | None = None, actor: dict = Depends(require_actor)):
    """R2：人确认权威 FormId / FieldKeys / banned_sources。"""
    try:
        payload = body or {}
        return json_ok(
            service.adjudicate_leaf_reverse(
                job_id,
                actor["actor_id"],
                form_id=str(payload.get("form_id") or ""),
                field_keys=list(payload.get("field_keys") or []),
                banned_sources=list(payload.get("banned_sources") or []),
                confirm_authoritative=bool(payload.get("confirm_authoritative", True)),
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.post("/jobs/{job_id}/advance")
def advance_job(job_id: str, actor: dict = Depends(require_actor)):
    """R3→R4：金样门禁后写入 项目组/{真实系统}/系统模块/模块/功能（R3/R4）。"""
    try:
        return json_ok(service.advance_leaf_reverse(job_id, actor["actor_id"]))
    except ArwError as e:
        return from_arw(e)


class R5Body(BaseModel):
    """R5 可选结案口径；缺省 full≡现网硬门。"""

    closure_mode: str | None = None
    slice_unit_ids: list[str] | None = None


@router.post("/jobs/{job_id}/r5")
def r5_job(
    job_id: str,
    actor: dict = Depends(require_actor),
    body: R5Body | None = None,
):
    """
    R5：契约桥 → 代码包/lookup → 叶黄金字段核验。

    功能：消 awaiting_r5；仍 needs_human（非 succeeded）。
    body 可选：closure_mode=full|slice + slice_unit_ids。
    """
    try:
        payload = body.model_dump(exclude_none=True) if body is not None else None
        return json_ok(service.r5_leaf_reverse(job_id, actor["actor_id"], request_body=payload))
    except ArwError as e:
        return from_arw(e)


@router.delete("/{project_id}")
def delete_project(project_id: str, actor: dict = Depends(require_actor)):
    try:
        return json_ok(service.delete_project(project_id, actor["actor_id"]))
    except ArwError as e:
        return from_arw(e)


@router.get("/{project_id}")
def get_project(project_id: str):
    try:
        return json_ok(service.get_project(project_id))
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/discover")
def discover(project_id: str, actor: dict = Depends(require_actor)):
    try:
        return json_ok(service.discover_map(project_id, actor["actor_id"]))
    except ArwError as e:
        return from_arw(e)


@router.get("/{project_id}/map")
def get_map(project_id: str):
    try:
        return json_ok(service.get_map(project_id))
    except ArwError as e:
        return from_arw(e)


@router.get("/{project_id}/map/summary")
def map_summary(project_id: str):
    try:
        return json_ok(service.map_summary(project_id))
    except ArwError as e:
        return from_arw(e)


@router.get("/{project_id}/map/modules/{module_id}/functions")
def module_functions(project_id: str, module_id: str):
    try:
        return json_ok(service.list_module_functions(project_id, module_id))
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/catalog/reconcile")
def catalog_reconcile(project_id: str, actor: dict = Depends(require_actor)):
    try:
        return json_ok(service.run_reconcile(project_id, actor["actor_id"]))
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/catalog/structure-precheck")
def catalog_structure_precheck(
    project_id: str,
    body: StructurePrecheckBody | None = None,
    actor: dict = Depends(require_actor),
):
    try:
        mid = body.module_id if body else None
        fid = body.function_id if body else None
        return json_ok(
            service.run_structure_precheck(
                project_id,
                actor["actor_id"],
                module_id=mid,
                function_id=fid,
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.get("/{project_id}/catalog/structure-precheck/progress")
def catalog_structure_precheck_progress(project_id: str):
    """L1 预核进度（真实已完成数；可无 actor）。"""
    try:
        return json_ok(service.get_structure_precheck_progress(project_id))
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/catalog/rea-reach")
def catalog_rea_reach(project_id: str, actor: dict = Depends(require_actor)):
    try:
        return json_ok(service.run_rea_reach(project_id, actor["actor_id"]))
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/catalog/probe")
def catalog_probe(
    project_id: str,
    body: ProbeBody | None = None,
    actor: dict = Depends(require_actor),
):
    try:
        lim = body.limit if body else 200
        return json_ok(service.run_probes(project_id, actor["actor_id"], limit=lim))
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/nodes/{node_id}/standby")
def promote_standby(project_id: str, node_id: str, actor: dict = Depends(require_actor)):
    try:
        return json_ok(service.promote_standby(project_id, node_id, actor["actor_id"]))
    except ArwError as e:
        return from_arw(e)


@router.put("/{project_id}/nodes/{node_id}/flow")
def put_flow(project_id: str, node_id: str, body: dict | None = None, actor: dict = Depends(require_actor)):
    """人编辑业务流（节点「+」后保存）；须再 POST .../flow/verify。"""
    try:
        return json_ok(
            service.put_business_flow(
                project_id, node_id, actor["actor_id"], body or {}
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/nodes/{node_id}/flow/ensure")
def ensure_flow(project_id: str, node_id: str, actor: dict = Depends(require_actor)):
    """从已有 profile.ops 生成业务流（补旧预核；零 LLM）。"""
    try:
        return json_ok(
            service.ensure_business_flow_node(project_id, node_id, actor["actor_id"])
        )
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/nodes/{node_id}/flow/suggest")
def suggest_flow(
    project_id: str,
    node_id: str,
    body: dict | None = None,
    actor: dict = Depends(require_actor),
):
    """业务描述 → FormOperation 候选（本刀启发式，零 LLM）。"""
    try:
        payload = body or {}
        return json_ok(
            service.suggest_flow_mapping(
                project_id,
                node_id,
                actor["actor_id"],
                user_description=str(payload.get("user_description") or ""),
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/nodes/{node_id}/flow/verify")
def verify_flow(
    project_id: str,
    node_id: str,
    body: dict | None = None,
    actor: dict = Depends(require_actor),
):
    """确定性核查业务流（不调用 LLM）。"""
    try:
        payload = body or {}
        use = None
        if isinstance(payload.get("business_flow"), dict):
            use = payload["business_flow"]
        elif isinstance(payload.get("nodes"), list):
            use = payload
        return json_ok(
            service.verify_business_flow_node(
                project_id, node_id, actor["actor_id"], flow=use
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.get("/{project_id}/suspects")
def suspects(project_id: str):
    try:
        return json_ok(service.list_suspects(project_id))
    except ArwError as e:
        return from_arw(e)


@router.patch("/{project_id}/map/nodes/{node_id}")
def patch_node(project_id: str, node_id: str, body: NodePatch, actor: dict = Depends(require_actor)):
    try:
        return json_ok(
            service.update_node(
                project_id,
                node_id,
                actor_id=actor["actor_id"],
                name=body.name,
                parent_id=body.parent_id,
                status=body.status,
                closed_loop=body.closed_loop,
                verb=body.verb,
                inputs=body.inputs,
                outputs=body.outputs,
                confuse_with=body.confuse_with,
                gold_samples=body.gold_samples,
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/map/confirm")
def confirm(project_id: str, actor: dict = Depends(require_actor)):
    try:
        return json_ok(service.confirm_map(project_id, actor["actor_id"]))
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/nodes/{node_id}/reverse")
def reverse_leaf(
    project_id: str,
    node_id: str,
    body: dict | None = None,
    actor: dict = Depends(require_actor),
):
    """R0–R1。async=true 时立刻返回 job_id，前端轮询进度。capture_mode 缺省 read_only。"""
    try:
        payload = body or {}
        return json_ok(
            service.start_leaf_reverse(
                project_id,
                node_id,
                actor["actor_id"],
                include_edited_flow=bool(payload.get("include_edited_flow", False)),
                # 前端传 async:true 看实时进度；单测不传则同步，立刻拿结果
                async_mode=bool(payload.get("async", False)),
                capture_mode=str(payload.get("capture_mode") or "read_only"),
            )
        )
    except ArwError as e:
        return from_arw(e)


# ---------------------------------------------------------------------------
# 先验资料台 /prior/*（E1 + E2/E6 + E3/E5）
# 关旗 → HTTP 200 + enabled:false，零写盘；写路由强制 require_actor。
# ---------------------------------------------------------------------------


@router.get("/{project_id}/prior/status")
def prior_status(project_id: str):
    """
    功能：先验旗与 scaffold 状态。
    业务含义：前端据此决定 fixture vs 真 API；关旗不 ensure。
    """
    try:
        return json_ok(prior_library.status(project_id))
    except ArwError as e:
        return from_arw(e)


@router.get("/{project_id}/prior/crawler/status")
def prior_crawler_status(project_id: str):
    """功能：爬虫引擎探活（up/down/starting）。"""
    try:
        return json_ok(prior_crawler_gate.crawler_status(project_id))
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/prior/crawler/start")
def prior_crawler_start(
    project_id: str,
    actor: dict = Depends(require_actor),
):
    """功能：拉起/热身爬虫；loading 后返回拉起成功/失败。"""
    try:
        return json_ok(
            prior_crawler_gate.crawler_start(
                project_id, actor_id=actor["actor_id"]
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.get("/{project_id}/prior/connect-config")
def prior_connect_config_status(project_id: str):
    """功能：连接配置探活（无密钥明文）。"""
    try:
        return json_ok(prior_connect.connect_status(project_id))
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/prior/connect-config")
async def prior_connect_config_upload(
    project_id: str,
    file: UploadFile = File(...),
    actor: dict = Depends(require_actor),
):
    """功能：上传 connect.env → 项目组/{项目}/连接配置/。"""
    try:
        raw = await file.read()
        return json_ok(
            prior_connect.upload_connect_env(
                project_id,
                content=raw,
                actor_id=actor["actor_id"],
                filename=file.filename,
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.delete("/{project_id}/prior/connect-config")
def prior_connect_config_delete(
    project_id: str,
    actor: dict = Depends(require_actor),
):
    """功能：删除项目连接配置。"""
    try:
        return json_ok(
            prior_connect.delete_connect_env(
                project_id, actor_id=actor["actor_id"]
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.get("/{project_id}/prior/library")
def prior_library_list(project_id: str):
    """功能：列出 folders + docs（来自 library_index）。"""
    try:
        return json_ok(prior_library.list_library(project_id))
    except ArwError as e:
        return from_arw(e)


@router.get("/{project_id}/prior/library/reconcile")
def prior_library_reconcile(project_id: str):
    """
    功能：只读对账——预览缓存左轴 vs 资料库 index。
    业务含义：资料库步「核查仓库」弹窗；不写盘、不爬网、不改现有入库链路。
    """
    try:
        return json_ok(prior_reconcile.reconcile_library(project_id))
    except ArwError as e:
        return from_arw(e)


@router.get("/{project_id}/prior/docs/{doc_id}")
def prior_doc_get(project_id: str, doc_id: str):
    """功能：文档元数据 + body；拒路径穿越。"""
    try:
        return json_ok(prior_library.get_doc(project_id, doc_id))
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/prior/upload")
async def prior_upload(
    project_id: str,
    file: UploadFile = File(...),
    folder: str = Form(default="笔记"),
    tier: str | None = Form(default=None),
    kind: str | None = Form(default=None),
    search_keyword: str | None = Form(default=None),
    actor: dict = Depends(require_actor),
):
    """
    功能：人上传入库（视为已批准）。
    业务含义：写 library + index + approvals；不改 system_label。
    """
    try:
        raw = await file.read()
        return json_ok(
            prior_library.upload(
                project_id,
                filename=file.filename or "upload.md",
                content=raw,
                folder=folder,
                actor_id=actor["actor_id"],
                mime=file.content_type,
                tier=tier or None,
                kind=kind or None,
                search_keyword=search_keyword or None,
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/prior/folders")
def prior_folder_create(
    project_id: str,
    body: PriorFolderCreate,
    actor: dict = Depends(require_actor),
):
    """功能：新建资料夹；禁 _assets。"""
    try:
        return json_ok(
            prior_library.create_folder(
                project_id, name=body.name, actor_id=actor["actor_id"]
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.patch("/{project_id}/prior/docs/{doc_id}")
def prior_doc_patch(
    project_id: str,
    doc_id: str,
    body: PriorDocPatch,
    actor: dict = Depends(require_actor),
):
    """功能：改名 / 改 folder / 可选写正文 body。"""
    try:
        return json_ok(
            prior_library.patch_doc(
                project_id,
                doc_id,
                actor_id=actor["actor_id"],
                name=body.name,
                folder=body.folder,
                body=body.body,
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.delete("/{project_id}/prior/docs/{doc_id}")
def prior_doc_delete(
    project_id: str,
    doc_id: str,
    confirm_source_missing: bool = False,
    actor: dict = Depends(require_actor),
):
    """功能：删文档；被引用时 source_missing 警告，须 confirm_source_missing 才删。"""
    try:
        return json_ok(
            prior_library.delete_doc(
                project_id,
                doc_id,
                actor_id=actor["actor_id"],
                confirm_source_missing=confirm_source_missing,
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/prior/library/clear-for-reingest")
def prior_library_clear_for_reingest(
    project_id: str,
    confirm: bool = False,
    actor: dict = Depends(require_actor),
):
    """
    功能：查找步确认后清空 library 并重置已批 inbox → pending，再按勾选重入。
    业务含义：不碰规则文档/连接配置；须 confirm=true。
    """
    try:
        return json_ok(
            prior_library.clear_library_for_reingest(
                project_id,
                actor_id=actor["actor_id"],
                confirm=confirm,
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.delete("/{project_id}/prior/folders/{folder_id}")
def prior_folder_delete(
    project_id: str,
    folder_id: str,
    confirm_non_empty: bool = False,
    actor: dict = Depends(require_actor),
):
    """功能：删资料夹；禁删 _assets；非空须 confirm_non_empty。"""
    try:
        return json_ok(
            prior_library.delete_folder(
                project_id,
                folder_id,
                actor_id=actor["actor_id"],
                confirm_non_empty=confirm_non_empty,
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/prior/fetch-url")
def prior_fetch_url(
    project_id: str,
    body: PriorFetchUrlBody,
    actor: dict = Depends(require_actor),
):
    """
    功能：S0c 拉取 URL；默认预览，commit_approved=true 才入库。
    业务含义：失败只 fetch_log；超时 30s；默认优先 .cache 回填。
    """
    try:
        return json_ok(
            prior_library.fetch_url(
                project_id,
                url=body.url,
                folder=body.folder,
                actor_id=actor["actor_id"],
                tier=body.tier,
                kind=body.kind,
                channel=body.channel,
                official_pending=body.official_pending,
                search_keyword=body.search_keyword,
                commit_approved=body.commit_approved,
                filename=body.filename,
                force_refresh=body.force_refresh,
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.put("/{project_id}/prior/preview-cache")
def prior_preview_cache_put(
    project_id: str,
    body: PriorPreviewCacheSaveBody,
    actor: dict = Depends(require_actor),
):
    """
    功能：查找步人改预览正文 → 写回 .cache/preview 原档。
    业务含义：入库只迁缓存，故修改必须先落缓存，不能只留在浏览器内存。
    """
    _ = actor
    from app.features.projects import prior_library as prior_lib
    from app.features.projects import prior_preview_cache
    from app.features.projects.prior_paths import (
        ensure_prior_scaffold,
        prior_root_for_label,
        resolve_system_label,
    )

    request_url = str(body.url or "").strip()
    aliases: list[str] = []
    try:
        label = resolve_system_label(project_id)
        root = prior_root_for_label(label, create=True)
        ensure_prior_scaffold(root)
        rewritten = prior_lib._prefer_docs_url(root, request_url)
        if rewritten and rewritten != request_url:
            aliases.append(rewritten)
    except Exception:  # noqa: BLE001
        pass
    try:
        return json_ok(
            prior_preview_cache.update_preview_cache_body(
                project_id,
                url=request_url,
                body=body.body,
                channel=body.channel,
                alias_urls=aliases,
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.get("/{project_id}/prior/preview-cache")
def prior_preview_cache_get(
    project_id: str,
    url: str,
    channel: str | None = None,
):
    """
    功能：只读回填未入库预览缓存（不触发网络抓取）。
    业务含义：刷新后选中任意渠道条目，有 .cache 即显示；门户改写 URL 别名可命中。
    """
    from app.features.projects import prior_library as prior_lib
    from app.features.projects import prior_preview_cache
    from app.features.projects.prior_paths import (
        ensure_prior_scaffold,
        prior_root_for_label,
        resolve_system_label,
    )

    request_url = str(url or "").strip()
    aliases: list[str] = []
    try:
        label = resolve_system_label(project_id)
        root = prior_root_for_label(label, create=True)
        ensure_prior_scaffold(root)
        rewritten = prior_lib._prefer_docs_url(root, request_url)
        if rewritten and rewritten != request_url:
            aliases.append(rewritten)
    except Exception:  # noqa: BLE001
        pass

    hit = prior_preview_cache.load_preview_cache(
        project_id,
        url=request_url,
        channel=channel,
        alias_urls=aliases,
    )
    if hit:
        return json_ok(hit)
    # GitHub：无 preview json 时仅从已落盘仓包回填——禁止在 GET 路径联网爬取
    ch = str(channel or "").strip().lower()
    if ch == "github" or "github.com" in str(request_url).lower():
        try:
            from app.features.projects import prior_github_adapter

            cached_only = prior_github_adapter.load_cached_preview_bundle(
                project_id,
                url=request_url,
            )
            if cached_only and cached_only.get("ok"):
                prior_preview_cache.save_preview_cache(
                    project_id,
                    url=request_url,
                    channel="github",
                    payload=cached_only,
                )
                return json_ok(cached_only)
        except Exception:  # noqa: BLE001
            pass
    return json_ok({"enabled": True, "ok": False, "from_cache": False, "error": "cache_miss"})


@router.post("/{project_id}/prior/github/file")
def prior_github_file(
    project_id: str,
    body: PriorGithubFileBody,
    actor: dict = Depends(require_actor),
):
    """
    功能：GitHub 仓树点文件 → 真实内容（物化/zip/raw）。
    业务含义：仅本项目 .cache|library/GitHub；不伤其它渠道。
    """
    _ = actor
    try:
        return json_ok(
            prior_github_adapter.read_repo_file(
                project_id,
                owner=body.owner,
                repo=body.repo,
                path=body.path,
                ref=body.ref,
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.get("/{project_id}/prior/rule-docs")
def prior_rule_docs_list(project_id: str, rel: str | None = None):
    """功能：列出项目「系统规则文档/」（含文件夹；query rel 下钻）。"""
    try:
        return json_ok(prior_rule_docs.list_rule_docs(project_id, rel=rel))
    except ArwError as e:
        return from_arw(e)


@router.get("/{project_id}/prior/rule-docs/content")
def prior_rule_docs_content(project_id: str, name: str):
    """功能：读规则文档正文（文本类）。"""
    try:
        return json_ok(prior_rule_docs.get_rule_doc_content(project_id, name=name))
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/prior/rule-docs/upload")
async def prior_rule_docs_upload(
    project_id: str,
    file: UploadFile = File(...),
    actor: dict = Depends(require_actor),
):
    """功能：真上传到系统规则文档/。"""
    try:
        raw = await file.read()
        return json_ok(
            prior_rule_docs.upload_rule_doc(
                project_id,
                filename=file.filename or "rule.md",
                content=raw,
                actor_id=str(actor.get("actor_id") or actor.get("id") or "actor"),
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.delete("/{project_id}/prior/rule-docs")
def prior_rule_docs_delete(
    project_id: str,
    name: str,
    actor: dict = Depends(require_actor),
):
    """功能：删除规则文档文件。"""
    try:
        return json_ok(
            prior_rule_docs.delete_rule_doc(
                project_id,
                name=name,
                actor_id=str(actor.get("actor_id") or actor.get("id") or "actor"),
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.get("/{project_id}/prior/supplement-docs")
def prior_supplement_docs_list(project_id: str, rel: str | None = None):
    """功能：列出项目「补充资料/」（含文件夹；query rel 下钻）。"""
    try:
        return json_ok(prior_supplement_docs.list_supplement_docs(project_id, rel=rel))
    except ArwError as e:
        return from_arw(e)


@router.get("/{project_id}/prior/supplement-docs/content")
def prior_supplement_docs_content(project_id: str, name: str):
    """功能：读补充资料正文（文本类）。"""
    try:
        return json_ok(prior_supplement_docs.get_supplement_doc_content(project_id, name=name))
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/prior/supplement-docs/upload")
async def prior_supplement_docs_upload(
    project_id: str,
    file: UploadFile = File(...),
    actor: dict = Depends(require_actor),
):
    """功能：真上传到补充资料/。"""
    try:
        raw = await file.read()
        return json_ok(
            prior_supplement_docs.upload_supplement_doc(
                project_id,
                filename=file.filename or "supplement.md",
                content=raw,
                actor_id=str(actor.get("actor_id") or actor.get("id") or "actor"),
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.delete("/{project_id}/prior/supplement-docs")
def prior_supplement_docs_delete(
    project_id: str,
    name: str,
    actor: dict = Depends(require_actor),
):
    """功能：删除补充资料文件。"""
    try:
        return json_ok(
            prior_supplement_docs.delete_supplement_doc(
                project_id,
                name=name,
                actor_id=str(actor.get("actor_id") or actor.get("id") or "actor"),
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/prior/search")
def prior_search(
    project_id: str,
    body: PriorSearchBody,
    actor: dict = Depends(require_actor),
):
    """
    功能：E6 四渠道真搜 → inbox（候选必有 tier）。
    业务含义：须 AGENT_SEARCH 旗；空关键词拒绝；不改 system_label。
    """
    try:
        return json_ok(
            prior_agent_search.run_agent_search(
                project_id,
                keyword=body.keyword,
                actor_id=actor["actor_id"],
                include_forum_aux=body.include_forum_aux,
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/prior/confirm-official")
def prior_confirm_official(
    project_id: str,
    body: PriorConfirmOfficialBody,
    actor: dict = Depends(require_actor),
):
    """功能：§7.1.6 人点选确认官网域 → 写入 sources official。"""
    try:
        return json_ok(
            prior_agent_search.confirm_official(
                project_id,
                host=body.host,
                base_url=body.base_url,
                actor_id=actor["actor_id"],
                candidate_id=body.candidate_id,
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.get("/{project_id}/prior/inbox")
def prior_inbox_list(project_id: str):
    """功能：E2 列出 inbox 候选。"""
    try:
        return json_ok(prior_inbox.list_inbox(project_id))
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/prior/inbox/manual")
def prior_inbox_manual_add(
    project_id: str,
    body: PriorManualAddBody,
    actor: dict = Depends(require_actor),
):
    """
    功能：当前渠道 Tab 人手加爬取地址 → inbox（source=manual）。
    业务含义：URL 与 Tab 不符硬拦；不进「全部」添加；搜索不冲掉 manual pending。
    """
    try:
        return json_ok(
            prior_inbox.add_manual_candidate(
                project_id,
                url=body.url,
                channel=body.channel,
                actor_id=actor["actor_id"],
                title=body.title,
                from_connect=bool(body.from_connect),
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/prior/inbox/{candidate_id}/approve")
def prior_inbox_approve(
    project_id: str,
    candidate_id: str,
    body: PriorApproveBody | None = None,
    actor: dict = Depends(require_actor),
):
    """功能：E2 人批准 → 入 library；可选 body_override。"""
    try:
        return json_ok(
            prior_inbox.approve_candidate(
                project_id,
                candidate_id,
                actor_id=actor["actor_id"],
                commit_fetch=(body.commit_fetch if body else True),
                body_override=(body.body_override if body else None),
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/prior/inbox/{candidate_id}/reject")
def prior_inbox_reject(
    project_id: str,
    candidate_id: str,
    body: PriorRejectBody | None = None,
    actor: dict = Depends(require_actor),
):
    """功能：E2 人拒绝候选。"""
    try:
        return json_ok(
            prior_inbox.reject_candidate(
                project_id,
                candidate_id,
                actor_id=actor["actor_id"],
                reason=(body.reason if body else ""),
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/prior/structure/dry-run")
def prior_structure_dry_run(
    project_id: str,
    actor: dict = Depends(require_actor),
):
    """功能：E3 P1 dry-run（不写三表）。"""
    try:
        _ = actor
        return json_ok(prior_structure.structure_dry_run(project_id))
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/prior/structure/apply")
def prior_structure_apply(
    project_id: str,
    actor: dict = Depends(require_actor),
):
    """功能：E3 P1 apply 写三硬表。"""
    try:
        return json_ok(
            prior_structure.structure_apply(
                project_id, actor_id=actor["actor_id"]
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/prior/dispatch")
def prior_dispatch(
    project_id: str,
    body: PriorDispatchBody,
    actor: dict = Depends(require_actor),
):
    """功能：E3 P2 投影到叶 先验/假设.json。"""
    try:
        return json_ok(
            prior_structure.dispatch_to_leaf(
                project_id,
                actor_id=actor["actor_id"],
                project_name=body.project_name,
                module_name=body.module_name,
                function_name=body.function_name,
            )
        )
    except ArwError as e:
        return from_arw(e)


@router.post("/{project_id}/prior/hypotheses/{hypothesis_id}/promote")
def prior_promote(
    project_id: str,
    hypothesis_id: str,
    body: PriorPromoteBody,
    actor: dict = Depends(require_actor),
):
    """功能：E5 升格 hypothesis 状态。"""
    try:
        return json_ok(
            prior_structure.promote_hypothesis(
                project_id,
                hypothesis_id,
                actor_id=actor["actor_id"],
                status=body.status,
                project_name=body.project_name,
                module_name=body.module_name,
                function_name=body.function_name,
            )
        )
    except ArwError as e:
        return from_arw(e)
