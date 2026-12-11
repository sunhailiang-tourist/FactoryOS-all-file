"""
业务流步骤描述 → FormOperation 候选（启发式 · 零 LLM）。

作用：用户用业务话描述一步时，给出本叶 ops 内的映射建议。
上游：projects.flow_suggest。下游：前端展示候选；人点选后写 mapped_op_id。
关联：架构落地-优化步骤-业务流A方案-描述输入与AI建议映射.md。
绝对门禁：候选必须 ⊆ 传入 ops；不得标 verified。
"""

from __future__ import annotations

from typing import Any

# 长词优先（反审核先于审核）
_KEYWORD_RULES: tuple[tuple[tuple[str, ...], str], ...] = (
    (("反审核", "unaudit", "un-audit"), "UnAudit"),
    (("审核", "audit"), "Audit"),
    (("提交", "submit"), "Submit"),
    (("保存", "save"), "Save"),
    (("草稿", "draft"), "Draft"),
    (("删除", "delete", "remove"), "Delete"),
    (("编辑", "修改", "edit"), "Edit"),
    (("新建", "新增", "new"), "New"),
    (("查看", "view"), "View"),
    (("复制", "copy"), "Copy"),
    (("关闭", "close"), "Close"),
    (("启用", "enable"), "Enable"),
    (("禁用", "disable"), "Disable"),
)

_OP_ZH: dict[str, str] = {
    "Draft": "草稿",
    "Save": "保存",
    "Submit": "提交",
    "Audit": "审核",
    "UnAudit": "反审核",
    "Delete": "删除",
    "Edit": "编辑",
    "New": "新建",
    "View": "查看",
    "Copy": "复制",
    "Close": "关闭",
    "Enable": "启用",
    "Disable": "禁用",
}


def op_title_zh(op_id: str, op_name: str = "") -> str:
    """规范 Id / name → 中文步骤名。"""
    oid = (op_id or "").strip()
    if oid in _OP_ZH:
        return _OP_ZH[oid]
    low = oid.lower()
    for k, v in _OP_ZH.items():
        if k.lower() == low:
            return v
    name = (op_name or "").strip()
    if name:
        for k, v in _OP_ZH.items():
            if name.lower() == k.lower() or name == v:
                return v
        return name
    return oid or "未知步骤"


def match_keyword_op_ids(text: str) -> list[str]:
    """
    从描述中命中的规范 op_id 列表（可多个）。

    功能：供 suggest 与确定性核查共用；不调用 LLM。
    """
    raw = (text or "").strip().lower()
    if not raw:
        return []
    # 保留中文原串再拼一份小写英文
    original = (text or "").strip()
    blob = f"{original} {raw}"
    hits: list[str] = []
    seen: set[str] = set()
    for keys, canon in _KEYWORD_RULES:
        if any(k.lower() in blob.lower() or k in original for k in keys):
            if canon not in seen:
                seen.add(canon)
                hits.append(canon)
    return hits


def resolve_unique_op_from_text(
    text: str,
    ops: list[dict[str, str]],
) -> str | None:
    """
    描述对 ops 唯一关键词命中时返回规范 Id，否则 None。

    上游：verify human 节点。下游：写 mapped / evidence。
    """
    universe = {_norm_id(o) for o in ops if _norm_id(o)}
    hits = [h for h in match_keyword_op_ids(text) if h in universe]
    if len(hits) == 1:
        return hits[0]
    return None


def _norm_id(op: dict[str, str]) -> str:
    return str(op.get("id") or "").strip()


def suggest_from_description(
    user_description: str,
    ops: list[dict[str, str]],
    *,
    limit: int = 5,
) -> dict[str, Any]:
    """
    启发式建议：描述关键词 ∩ 本叶 ops。

    返回 candidates 按 score 降序；engine 固定 heuristic_v1。
    """
    desc = (user_description or "").strip()
    universe = { _norm_id(o): str(o.get("name") or o.get("id") or "").strip() for o in ops if _norm_id(o) }
    hits = match_keyword_op_ids(desc)
    candidates: list[dict[str, Any]] = []
    for i, hid in enumerate(hits):
        if hid not in universe:
            continue
        score = max(0.5, 0.95 - i * 0.08)
        candidates.append(
            {
                "op_id": hid,
                "op_name": universe[hid],
                "score": round(score, 2),
                "reason": f"描述含「{op_title_zh(hid)}」相关词，对齐本叶 FormOperation:{hid}",
            }
        )
    # 精确等于中文名 / name
    for oid, oname in universe.items():
        zh = op_title_zh(oid, oname)
        if desc == zh or desc.lower() == oname.lower() or desc.lower() == oid.lower():
            if not any(c["op_id"] == oid for c in candidates):
                candidates.insert(
                    0,
                    {
                        "op_id": oid,
                        "op_name": oname,
                        "score": 1.0,
                        "reason": f"描述与操作名精确一致（{zh}/{oid}）",
                    },
                )
    candidates.sort(key=lambda c: float(c.get("score") or 0), reverse=True)
    return {
        "candidates": candidates[: max(1, int(limit))],
        "engine": "heuristic_v1",
        "ops_universe_size": len(universe),
    }


__all__ = [
    "suggest_from_description",
    "match_keyword_op_ids",
    "resolve_unique_op_from_text",
    "op_title_zh",
]
