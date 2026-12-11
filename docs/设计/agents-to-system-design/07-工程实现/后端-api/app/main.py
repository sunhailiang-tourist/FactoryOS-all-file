"""
ARW API 入口。

作用：挂载平台与全部 Must 路由；启动 Meta/actors/cursor agent。
业务关联：API-MUST 全表 · SLICE S0–S7。
上游：uvicorn。
下游：features/* · adapters/*。
关联文档：架构 v1.2 · 平台落地线。
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.features.agents_registry import service as agents_service
from app.features.agents_registry.controller import router as agents_router
from app.features.audit.controller import router as audit_router
from app.features.authorization.controller import router as authz_router
from app.features.browser_explore.controller import router as browser_explore_router
from app.features.capabilities.controller import router as caps_router
from app.features.coding.controller import router as coding_router
from app.features.evidence.controller import router as evidence_router
from app.features.gates.controller import router as gates_router
from app.features.pipeline.controller import router as pipeline_router
from app.features.projects.controller import router as projects_router
from app.features.warehouse.controller import router as warehouse_router
from app.features.publish.controller import router as publish_router
from app.features.targets.controller import router as targets_router
from app.features.verify.controller import router as verify_router
from app.platform.actors import list_actors, seed_actors
from app.platform.connection_defaults import load_connection_defaults
from app.platform.errors import ArwError
from app.platform.http_util import from_arw, json_ok
from app.platform.sqlite_meta import init_schema
from app.platform.status_codes import list_codes


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_schema()
    seed_actors()
    agents_service.seed_cursor()
    try:
        yield
    finally:
        # 关 API / reload 停机：摸路与补跑 worker 一并停跑（禁止孤儿占 CDP）
        try:
            from adapters.browser_use.port import stop_all_running_on_shutdown

            stop_all_running_on_shutdown(reason="API 关闭/重启，强制停跑")
        except Exception:  # noqa: BLE001 — 关闭路径不得抛穿
            pass


app = FastAPI(title="ARW API", version="0.2.0-s0-s7", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ArwError)
async def arw_exception_handler(_request: Request, exc: ArwError):
    return from_arw(exc)


@app.get("/health")
def health():
    return json_ok({"status": "up"})


@app.get("/api/v1/meta/status-codes")
def meta_status_codes():
    return json_ok({"codes": list_codes()})


@app.get("/api/v1/meta/actors")
def meta_actors():
    return json_ok({"actors": list_actors()})


@app.get("/api/v1/meta/connection-defaults")
def meta_connection_defaults():
    """本地 .env 预填（新建项目用）；勿用于生产公开部署。"""
    return json_ok(load_connection_defaults())


for r in (
    authz_router,
    targets_router,
    projects_router,
    warehouse_router,
    pipeline_router,
    evidence_router,
    caps_router,
    gates_router,
    coding_router,
    browser_explore_router,
    verify_router,
    publish_router,
    audit_router,
    agents_router,
):
    app.include_router(r)
