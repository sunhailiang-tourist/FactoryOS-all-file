# ARW 全量回归报告（P0/P1 后深度复测）

**日期**：2026-10-21  
**入口**：`bash 07-工程实现/scripts/ci.sh`  
**结果**：**ARW CI ALL GREEN**

## 汇总

| 门禁 | 结果 |
|------|------|
| pytest（非 integration） | **19 passed** |
| coverage `app`+`adapters` | **82.51%**（门禁 ≥80%） |
| integration 现场黄金对照 | **1 passed**（账套含 `T_SAL_ORDER`） |
| 前端 `tsc --noEmit` | **OK** |
| Playwright E2E | **1 passed**（IT→目标系统→向导→探测） |

## P0 / P1 已落地

| 项 | 落点 |
|----|------|
| 阶段自然推进 | `pipeline/stages.py` 对齐架构 §8.2；probe/证据/提交审核/Gate/编码/Verify/Publish 驱动 |
| CI 固定脚本 | `scripts/ci.sh` + `.github/workflows/arw-ci.yml` |
| 现场查价 vs 黄金 | `tests/test_integration_live_gold.py`（`pytest.mark.integration`） |
| SchemaCrawler CLI | `resolve_schemacrawler_bin` + CLI 注入测常绿；无 CLI→INFORMATION_SCHEMA |
| 覆盖率门禁 | `--cov-fail-under=80` |
| Playwright | `前端-web/e2e/it_targets_flow.spec.ts`（本机 Chrome channel） |

## 业务链断言（垂直）

授权绑定(stage1) → probe(2) → REA 证据(3) → capability `in_review`(4) → Gate(5) → Cursor 工件 → complete(6) → Verify 真 lookup(7) → Publish/MCP(8) → 审计脱敏；并覆盖 `GATE_BLOCKED` / `SOD_VIOLATION` / `VERIFY_FAILED` / `PUBLISH_FROZEN` / `DESENSITIZE_REQUIRED` / REA 无 HAR 显式失败。

## 复跑命令

```bash
bash docs/设计/agents-to-system-design/07-工程实现/scripts/ci.sh
# 含现场库：
cd docs/设计/agents-to-system-design/07-工程实现/后端-api
source .venv/bin/activate && PYTHONPATH=. pytest -v --rootdir=.
```
