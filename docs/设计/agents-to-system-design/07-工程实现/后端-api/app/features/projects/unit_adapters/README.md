# unit_adapters · 能力单元适配器

**是什么**：按 `kind` 为每个 Capability Unit 独立生成/核验可执行产物的插件层。  
**不是什么**：不改 Job 相位；不写 Job SQLite；不把 side_ops 伪装成单据主链；无证据不得假绿。

## 子路径

| 文件 | 用途 |
|------|------|
| `types.py` | 上下文 / 结果 DTO |
| `registry.py` | kind → adapter（开闭） |
| `lookup_eq.py` | 委托叶壳 `R5/代码包/`（现网 write_mvc） |
| `form_operation.py` | 并列操作可执行包：`noop` / `local_replay` / `http_session` |
| `flow_chain.py` | 主链/子链可执行编排（含 M3 分量） |

## 证据

见上级 `unit_evidence.py`：`R1/unit_bindings.json` · HAR 弱命中 · 标题「空操作」→ noop。

## 门禁

- 新增 kind：只加适配器 + 注册表项，禁止在 `reverse_jobs` 写巨型 if。  
- 无证据不得 `unit_verified`。  
- 叶闸：任一 `unit_blocked` → `r5_blocked`。  
- 回归：`pytest tests/test_capability_units_expand.py tests/test_units_advance_and_r5.py tests/test_unit_evidence_and_m3.py`

## 文档

- [`架构落地-优化步骤-真逆向R5全量可执行一步到位.md`](../../../../02-技术架构/架构落地-优化步骤-真逆向R5全量可执行一步到位.md)
- [`架构落地-优化步骤-真逆向多能力单元独立实现.md`](../../../../02-技术架构/架构落地-优化步骤-真逆向多能力单元独立实现.md)
