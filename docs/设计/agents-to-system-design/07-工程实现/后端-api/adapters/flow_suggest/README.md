# flow_suggest — 业务流步骤描述 → FormOperation 候选

本目录是什么：把用户对某一步的**业务描述**映射到本叶已有 FormOperation 的建议列表。

| 子路径 | 用途 |
|--------|------|
| `__init__.py` | `suggest_from_description` · 本刀仅 `heuristic_v1` |

门禁：候选必须 ⊆ 调用方传入的 ops；不写 verified；不调用 LLM（本刀）。

关联：`架构落地-优化步骤-业务流A方案-描述输入与AI建议映射.md`
