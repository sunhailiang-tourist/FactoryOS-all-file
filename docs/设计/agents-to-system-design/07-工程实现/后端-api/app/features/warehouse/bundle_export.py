# -*- coding: utf-8 -*-
"""
资料仓库 · 整仓打包导出（独立只读模块）。

作用：按仓面 Tab 可观测路径一网打尽枚举/zip；供 status/download 与其它调用方复用。
业务关联：资料仓库「下载仓库资料」；规划 v0.1.1 / FD-v1.0.0。
上游：warehouse.controller bundle 路由。
下游：项目脚手架目录 + catalog/{project_id} + Meta（与 observe 同源）。
门禁：不写源仓；不打包 connect.env；不扫系统模块 R1–R6；不依赖 resource_map。
策略：只打「仓面能看见」的材料（盘树 + observe/Meta 投影），禁止扫整个项目根泄密。
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Literal

from app.features.projects import service as projects_service
from app.features.projects.prior_paths import resolve_system_label
from app.platform.errors import ArwError
from app.platform.sqlite_meta import connect
from app.platform.workspace import (
    PRIOR_DATA_DIRNAME,
    SQL_SCHEMA_DIRNAME,
    SUPPLEMENT_DOCS_DIRNAME,
    SYSTEM_RULES_DIRNAME,
    capability_project_dir,
    catalog_dir,
)

# 跳过的目录/文件名（仓面外 / 噪声 / 密钥）
_SKIP_DIR_NAMES = frozenset(
    {
        "__pycache__",
        ".git",
        ".cache",
        "_assets",
        "R1",
        "R2",
        "R3",
        "R4",
        "R5",
        "R6",
        "连接配置",
        "standby",
    }
)
_SECRET_NAMES = frozenset({"connect.env", ".env", ".env.local"})
_SKIP_FILE_NAMES = frozenset({".DS_Store", "Thumbs.db"}) | _SECRET_NAMES
_SAFE_SEG = re.compile(r"[^\w\u4e00-\u9fff.\-]+")
# 代码仓渠道：完整真源是 _repo.zip（盘上展开多为预览残树）
_CODE_CHANNELS = frozenset({"GitHub", "Gitee"})

# 条目源：磁盘文件 | 内存字节 | 内层 zip 成员（惰性读，避免一次性撑爆内存）
BundleSrc = Path | bytes | tuple[Literal["zipmem"], Path, str]
BundleEntry = tuple[str, BundleSrc]


def _project_root(project_id: str) -> Path:
    """功能：project_id → 项目组/{label}/。"""
    label = resolve_system_label(project_id)
    return capability_project_dir(project_name=label)


def _is_secret_path(rel: str) -> bool:
    """功能：相对路径是否密钥/连接配置。"""
    parts = rel.replace("\\", "/").split("/")
    if any(p in _SECRET_NAMES for p in parts):
        return True
    if "连接配置" in parts:
        return True
    return False


def _iter_files(root: Path) -> Iterator[Path]:
    """功能：递归列文件，跳过黑名单目录。"""
    if not root.is_dir():
        return
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in _SKIP_DIR_NAMES and not d.startswith(".")]
        base = Path(dirpath)
        for name in filenames:
            if name in _SKIP_FILE_NAMES or name.startswith("."):
                continue
            p = base / name
            if p.is_file():
                yield p


def _add_tree(
    entries: list[BundleEntry],
    *,
    zip_prefix: str,
    src_root: Path,
) -> None:
    """
    功能：把 src_root 下文件映射到 zip_prefix/相对路径。
    业务含义：有文件才追加；空树不建层。
    """
    if not src_root.is_dir():
        return
    for f in _iter_files(src_root):
        try:
            rel = f.relative_to(src_root).as_posix()
        except ValueError:
            continue
        if _is_secret_path(rel):
            continue
        arc = f"{zip_prefix.rstrip('/')}/{rel}".replace("//", "/")
        entries.append((arc, f))


def _strip_zipball_root(member: str) -> str | None:
    """
    功能：去掉 GitHub/Gitee zipball 顶层 {repo}-{sha}/ 前缀。
    返回仓内相对路径；目录条目返回 None。
    """
    name = member.replace("\\", "/").lstrip("/")
    if not name or name.endswith("/"):
        return None
    parts = name.split("/")
    if len(parts) >= 2:
        # zipball 惯例：首段为仓库根目录名
        return "/".join(parts[1:])
    return parts[0]


def _add_code_repo(
    entries: list[BundleEntry],
    *,
    zip_prefix: str,
    repo_dir: Path,
) -> None:
    """
    功能：代码仓（GitHub/Gitee）整仓打包。
    业务含义：仓面预览常只物化部分文件；完整代码在 _repo.zip。
    策略：保留 _repo.zip + _meta；并把 zip 内全量文件展开到「完整仓/」。
    """
    prefix = zip_prefix.rstrip("/")
    meta = repo_dir / "_meta.json"
    if meta.is_file():
        entries.append((f"{prefix}/_meta.json", meta))

    zpath = repo_dir / "_repo.zip"
    if zpath.is_file():
        entries.append((f"{prefix}/_repo.zip", zpath))
        try:
            with zipfile.ZipFile(zpath, "r") as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    inner = _strip_zipball_root(info.filename)
                    if not inner or _is_secret_path(inner):
                        continue
                    base = Path(inner).name
                    if base in _SKIP_FILE_NAMES:
                        continue
                    # 惰性成员：写外层 zip 时再读，避免大仓撑爆内存
                    entries.append((f"{prefix}/完整仓/{inner}", ("zipmem", zpath, info.filename)))
        except zipfile.BadZipFile:
            # zip 坏了则退回盘树，至少不丢预览残树
            _add_tree(entries, zip_prefix=prefix, src_root=repo_dir)
        return

    # 无整仓 zip：退回盘树全量
    _add_tree(entries, zip_prefix=prefix, src_root=repo_dir)


def _src_size(src: BundleSrc) -> int:
    """功能：估算条目字节。"""
    if isinstance(src, (bytes, bytearray)):
        return len(src)
    if isinstance(src, tuple) and src and src[0] == "zipmem":
        try:
            with zipfile.ZipFile(src[1], "r") as zf:
                return int(zf.getinfo(src[2]).file_size)
        except (OSError, KeyError, zipfile.BadZipFile):
            return 0
    try:
        return Path(src).stat().st_size  # type: ignore[arg-type]
    except OSError:
        return 0


def _write_entry(zf: zipfile.ZipFile, arc: str, src: BundleSrc) -> None:
    """功能：把一条 BundleSrc 写入外层 zip。"""
    if isinstance(src, (bytes, bytearray)):
        zf.writestr(arc, bytes(src))
        return
    if isinstance(src, tuple) and src and src[0] == "zipmem":
        _, zpath, member = src
        with zipfile.ZipFile(zpath, "r") as inner:
            zf.writestr(arc, inner.read(member))
        return
    zf.write(Path(src), arcname=arc)


def _safe_label(name: str) -> str:
    raw = (name or "project").strip() or "project"
    for ch in ("/", "\\", "\0", ":", "*", "?", '"', "<", ">", "|"):
        raw = raw.replace(ch, "_")
    return raw[:80] or "project"


def _safe_seg(name: str, *, fallback: str = "misc") -> str:
    """功能：zip 路径段消毒。"""
    s = _SAFE_SEG.sub("_", (name or "").strip()).strip("._") or fallback
    return s[:120]


def _form_id_from_inputs(inputs_json: str | None) -> str:
    try:
        raw = json.loads(inputs_json or "{}")
    except json.JSONDecodeError:
        return ""
    if not isinstance(raw, dict):
        return ""
    return str(raw.get("form_id") or "").strip()


def _add_sop_leaf_truth(entries: list[BundleEntry], project_id: str) -> None:
    """
    功能：把仓面 SOP 可观测叶真源（structure_json）全部打进包。
    业务含义：汇总壳≠叶真源；与 observe.get_sop_precheck_leaf 同源 Meta。
    路径：SQL识库/SOP功能预核/叶真源/{模块}/{leaf_id}.json + _manifest.json
    """
    conn = connect()
    try:
        rows = conn.execute(
            """
            SELECT f.id, f.name, f.path, f.status, f.lifecycle, f.sop_grade,
                   f.inputs_json, f.structure_json, f.updated_at, f.parent_id,
                   m.name AS module_name, m.path AS module_path
            FROM map_nodes f
            LEFT JOIN map_nodes m
              ON m.id = f.parent_id AND m.project_id = f.project_id AND m.kind = 'module'
            WHERE f.project_id = ? AND f.kind = 'function'
            ORDER BY COALESCE(m.name, ''), f.name
            """,
            (project_id,),
        ).fetchall()
    finally:
        conn.close()

    if not rows:
        return

    manifest_items: list[dict[str, Any]] = []
    packed = 0
    for r in rows:
        sj_raw = r["structure_json"] or ""
        present = bool(sj_raw) and sj_raw not in ("{}", "null")
        module_name = (r["module_name"] or "").strip() or "_未归属模块"
        leaf_id = str(r["id"])
        form_id = _form_id_from_inputs(r["inputs_json"])
        rel_arc = None
        if present:
            try:
                structure: Any = json.loads(sj_raw)
            except json.JSONDecodeError:
                structure = sj_raw
            payload = {
                "schema": "arw.warehouse.sop_precheck_leaf.v1",
                "project_id": project_id,
                "leaf_id": leaf_id,
                "name": r["name"],
                "path": r["path"] or "",
                "module_id": r["parent_id"],
                "module_name": module_name,
                "module_path": r["module_path"] or "",
                "sop_grade": r["sop_grade"] or "catalog_only",
                "form_id": form_id,
                "status": r["status"] or "",
                "lifecycle": r["lifecycle"] or "draft",
                "updated_at": r["updated_at"],
                "source": "meta.map_nodes.structure_json",
                "structure": structure,
            }
            out_bytes = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
            rel_arc = (
                f"SQL识库/SOP功能预核/叶真源/{_safe_seg(module_name)}/{_safe_seg(leaf_id)}.json"
            )
            entries.append((rel_arc, out_bytes))
            packed += 1
        manifest_items.append(
            {
                "leaf_id": leaf_id,
                "name": r["name"],
                "path": r["path"] or "",
                "module_name": module_name,
                "sop_grade": r["sop_grade"] or "catalog_only",
                "form_id": form_id,
                "has_structure": present,
                "arc": rel_arc,
            }
        )

    manifest = {
        "schema": "arw.warehouse.sop_precheck_leaf_manifest.v1",
        "project_id": project_id,
        "leaf_total": len(manifest_items),
        "leaf_with_structure": packed,
        "note": "与仓面 SOP 面板同源：壳在上级；叶真源=structure_json。",
        "leaves": manifest_items,
    }
    entries.append(
        (
            "SQL识库/SOP功能预核/叶真源/_manifest.json",
            json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"),
        )
    )


def collect_bundle_entries(project_id: str) -> list[BundleEntry]:
    """
    功能：枚举本项目仓面可观测条目 (zip内路径, 文件Path或bytes)。
    业务含义：唯一打包清单真源；其它功能复用本函数，禁止另写扫盘。
    范围：Tab 映射盘树（网络材料/规则/补充/sql结构）+ catalog 壳 + Meta 投影（菜单树/SOP叶）。
    """
    projects_service.get_project(project_id)
    root = _project_root(project_id)
    entries: list[BundleEntry] = []

    # —— 先验资料库 · 网络材料 ——
    # GitHub/Gitee：以 _repo.zip 为完整真源展开；其它渠道：整树递归。
    prior_root = root / PRIOR_DATA_DIRNAME
    lib = prior_root / "library"
    if lib.is_dir():
        for child in sorted(lib.iterdir()):
            if not child.is_dir():
                continue
            if child.name in _SKIP_DIR_NAMES or child.name.startswith("."):
                continue
            channel = child.name
            if channel in _CODE_CHANNELS:
                for repo_dir in sorted(child.iterdir()):
                    if not repo_dir.is_dir():
                        continue
                    if repo_dir.name.startswith(".") or repo_dir.name in _SKIP_DIR_NAMES:
                        continue
                    _add_code_repo(
                        entries,
                        zip_prefix=f"先验资料库/网络材料/{channel}/{repo_dir.name}",
                        repo_dir=repo_dir,
                    )
            else:
                _add_tree(
                    entries,
                    zip_prefix=f"先验资料库/网络材料/{channel}",
                    src_root=child,
                )

    # 仓面列表真源 index：仅当确有已登记 docs 时附带（空脚手架 index 不算有料）
    index_path = prior_root / "meta" / "library_index.json"
    if index_path.is_file():
        try:
            idx_obj = json.loads(index_path.read_text(encoding="utf-8"))
            docs = idx_obj.get("docs") if isinstance(idx_obj, dict) else None
            if isinstance(docs, list) and len(docs) > 0:
                entries.append(("先验资料库/网络材料/_meta/library_index.json", index_path))
        except (OSError, json.JSONDecodeError):
            pass

    # —— 规则 / 补充 ——
    _add_tree(entries, zip_prefix="先验资料库/规则文档", src_root=root / SYSTEM_RULES_DIRNAME)
    _add_tree(entries, zip_prefix="先验资料库/补充资料", src_root=root / SUPPLEMENT_DOCS_DIRNAME)

    # —— SQL · 完整结构 ——
    _add_tree(entries, zip_prefix="SQL识库/完整sql结构", src_root=root / SQL_SCHEMA_DIRNAME)

    # —— SQL · 全量功能抓取：catalog 内可观测 json + 菜单树投影 ——
    cdir = catalog_dir(project_id)
    if cdir.is_dir():
        for f in _iter_files(cdir):
            # 仅顶层/非 standby 已由 _iter_files 跳过 standby
            name = f.name
            if name.startswith("structure_precheck_"):
                # SOP 壳放到 SOP 分区
                entries.append((f"SQL识库/SOP功能预核/{name}", f))
            elif name.endswith(".json"):
                entries.append((f"SQL识库/全量功能抓取/{name}", f))

    try:
        from app.features.warehouse import observe

        mat = observe.sql_recognition_material(project_id, "sql_menu_tree")
        if mat.get("present") and mat.get("body"):
            entries.append(
                (
                    "SQL识库/全量功能抓取/SQL菜单识别目录树.json",
                    str(mat.get("body") or "").encode("utf-8"),
                )
            )
    except Exception:  # noqa: BLE001 — Meta 不可用则跳过快照
        pass

    # —— SQL · SOP 叶真源（仓面可点开的全部 structure_json）——
    try:
        _add_sop_leaf_truth(entries, project_id)
    except Exception:  # noqa: BLE001 — Meta 不可用则仅保留壳
        pass

    # 去重（同 arc 后者覆盖前者，避免 catalog 双挂）
    dedup: dict[str, BundleSrc] = {}
    for arc, src in entries:
        dedup[arc] = src
    return [(k, dedup[k]) for k in sorted(dedup.keys())]


def bundle_status(project_id: str) -> dict[str, Any]:
    """
    功能：整仓是否有可打包内容（供置灰与其它调用方）。
    返回：has_content / file_count / bytes_est / sections。
    """
    entries = collect_bundle_entries(project_id)
    section_counts: dict[str, int] = {}
    bytes_est = 0
    for arc, src in entries:
        top = arc.split("/", 1)[0] if "/" in arc else arc
        section_counts[top] = section_counts.get(top, 0) + 1
        bytes_est += _src_size(src)
    sections = [{"name": k, "file_count": v} for k, v in sorted(section_counts.items())]
    return {
        "channel": "warehouse.bundle",
        "mode": "read_only",
        "has_content": len(entries) > 0,
        "file_count": len(entries),
        "bytes_est": bytes_est,
        "sections": sections,
    }


def build_bundle_zip(project_id: str) -> tuple[Path, str, int]:
    """
    功能：生成临时 zip 文件；调用方负责删除。
    返回：(tmp_path, download_filename, file_count)。
    空仓：抛 ArwError。
    """
    entries = collect_bundle_entries(project_id)
    if not entries:
        raise ArwError(
            "ARW_VALIDATION_ERROR",
            "仓库暂无资料可下载",
            data={"reason": "warehouse_bundle_empty"},
        )

    label = _safe_label(resolve_system_label(project_id))
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    filename = f"{label}-仓库资料-{ts}.zip"

    fd, tmp_name = tempfile.mkstemp(prefix="arw_wh_bundle_", suffix=".zip")
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for arc, src in entries:
                _write_entry(zf, arc, src)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise

    return tmp_path, filename, len(entries)


__all__ = [
    "bundle_status",
    "build_bundle_zip",
    "collect_bundle_entries",
]
