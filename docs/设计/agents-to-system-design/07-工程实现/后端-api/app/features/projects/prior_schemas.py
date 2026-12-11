# -*- coding: utf-8 -*-
"""
先验资料台 · HTTP / 领域请求响应模型。

作用：Pydantic 合同；含可选 tier / search_keyword（审计，不改 system_label）。
业务关联：蓝图 §4.2 · §5 · §6。
上游：controller。
下游：prior_library。
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

TierLiteral = Literal["core", "secondary", "aux"]


class PriorDisabledPayload(BaseModel):
    """关旗统一载荷（HTTP 200）。"""

    enabled: bool = False
    reason: str = "prior_disabled"
    docs: list[Any] = Field(default_factory=list)
    folders: list[Any] = Field(default_factory=list)


class PriorFolderCreate(BaseModel):
    """新建资料夹。"""

    name: str = Field(description="文件夹显示名；禁 _assets")


class PriorDocPatch(BaseModel):
    """改名 / 改文件夹（拖拽）/ 可选正文。"""

    name: str | None = Field(default=None, description="新文件名")
    folder: str | None = Field(default=None, description="目标文件夹名")
    body: str | None = Field(
        default=None,
        description="可选 UTF-8 正文；省略≡不改内容；超 2MB 拒",
    )


class PriorApproveBody(BaseModel):
    """批准候选；可选入库前编辑正文。"""

    body_override: str | None = Field(
        default=None,
        description="人编辑后的入库正文；省略≡现网 fetch/摘要逻辑",
    )
    commit_fetch: bool = Field(
        default=True,
        description="无 body_override 时是否尝试 URL fetch",
    )


class PriorFolderDeleteQuery(BaseModel):
    """删夹附加确认。"""

    confirm_non_empty: bool = False


class PriorFetchUrlBody(BaseModel):
    """
    S0c 拉取 URL。
    业务含义：默认只预览；commit_approved=true 才入库（人确认）。
    """

    url: str = Field(description="http(s) 目标")
    folder: str = Field(default="笔记", description="入库目标夹")
    tier: TierLiteral | None = Field(
        default=None,
        description="core|secondary|aux；省略→null，禁止默认 core",
    )
    kind: str | None = Field(default=None, description="资料类型提示")
    channel: str | None = Field(
        default=None,
        description="github|gitee|official|openapi|forum；省略则按 host 推断",
    )
    official_pending: bool = Field(
        default=False,
        description="官网待确认时必须 true→拒绝抓取",
    )
    search_keyword: str | None = Field(
        default=None,
        description="关键词弹窗确认词；不写 projects.system_label",
    )
    commit_approved: bool = Field(
        default=False,
        description="人勾选确认后才写 library",
    )
    filename: str | None = Field(default=None, description="可选落盘名")
    force_refresh: bool = Field(
        default=False,
        description="true=忽略 .cache 预览缓存强制重抓；false=优先回填磁盘缓存",
    )


class PriorGithubFileBody(BaseModel):
    """GitHub 仓内读真实文件（懒加载）。"""

    owner: str = Field(description="仓库 owner")
    repo: str = Field(description="仓库名")
    path: str = Field(description="仓内相对路径")
    ref: str | None = Field(default=None, description="可选 commit/分支；默认 meta")


class PriorPreviewCacheSaveBody(BaseModel):
    """查找步核对后改正文 → 写回 .cache/preview 原档。"""

    url: str = Field(description="候选 URL（与预览缓存键一致）")
    body: str = Field(description="人编辑后的正文")
    channel: str | None = Field(default=None, description="渠道，参与缓存键")


class PriorSearchBody(BaseModel):
    """E6：关键词确认后开搜（不改 system_label）。"""

    keyword: str = Field(description="查找关键词；空禁搜")
    include_forum_aux: bool = Field(
        default=False,
        description="论坛扩召回；默认 false，产物仅 aux",
    )


class PriorConfirmOfficialBody(BaseModel):
    """§7.1.6 人点选确认官网域。"""

    host: str = Field(description="待确认官网 host，如 docs.example.com")
    base_url: str = Field(default="", description="可选基址；省略→https://{host}")
    candidate_id: str | None = Field(
        default=None, description="可选：关联 inbox 候选 id"
    )


class PriorRejectBody(BaseModel):
    """拒绝候选。"""

    reason: str = Field(default="", description="拒绝原因")


class PriorManualAddBody(BaseModel):
    """人手加爬取地址（归档到当前渠道 Tab）。"""

    url: str = Field(description="http(s) 目标")
    channel: str = Field(
        description="当前 Tab：github|gitee|official|openapi|forum|aux；禁止 all"
    )
    title: str | None = Field(default=None, description="可选标题；默认取 URL 末段")
    from_connect: bool = Field(
        default=False,
        description="来自连接配置 BASE_URL：允许 OpenAPI 渠道不要求 URL 含 openapi/swagger 字样",
    )


class PriorDispatchBody(BaseModel):
    """P2：投影到功能叶。"""

    project_name: str = Field(description="真实系统项目名（路径段）")
    module_name: str
    function_name: str


class PriorPromoteBody(BaseModel):
    """E5：升格假设状态。"""

    status: Literal["confirmed", "rejected", "rea_supported", "hypothesis"]
    project_name: str
    module_name: str
    function_name: str
