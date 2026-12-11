# Must API 合同（字段级最小集）

信封一律：`{ code, message, data, request_id, trace? }`。  
写操作头：`Idempotency-Key`（客户端 UUID）；`X-Actor-Id`（Must 本地身份）。

| Method | Path | 模块 | 请求要点 | data 要点 | 成功码 | 典型失败码 |
|--------|------|------|----------|-----------|--------|------------|
| GET | `/health` | platform | — | `{ status: "up" }` | ARW_OK | ARW_INTERNAL_ERROR |
| GET | `/api/v1/meta/status-codes` | platform | — | codes[] | ARW_OK | — |
| POST | `/api/v1/authorizations` | authorization | type, evidence_url, valid_until | authorization | ARW_OK | ARW_VALIDATION_ERROR |
| GET | `/api/v1/authorizations` | authorization | — | list | ARW_OK | — |
| POST | `/api/v1/targets` | targets | env, dsn_ref, authorization_id | target | ARW_OK | ARW_AUTHZ_MISSING |
| GET | `/api/v1/targets` | targets | — | list | ARW_OK | — |
| POST | `/api/v1/targets/{id}/probe` | targets | — | `{ reachable, latency_ms }` | ARW_OK | ARW_TARGET_UNREACHABLE, ARW_READONLY_VIOLATION, ARW_AUTHZ_MISSING |
| POST | `/api/v1/evidence/jobs` | evidence | target_id, adapter, work_item_id | job | ARW_ACCEPTED | ARW_CONFLICT, ARW_UPSTREAM_TIMEOUT |
| GET | `/api/v1/evidence/jobs/{id}` | evidence | — | job+summary | ARW_OK | ARW_NOT_FOUND |
| POST | `/api/v1/capabilities` | capabilities | capability JSON | capability | ARW_OK | ARW_VALIDATION_ERROR, ARW_FIDELITY_MISMATCH |
| GET/PATCH | `/api/v1/capabilities/{id}` | capabilities | patch 仅 draft | capability | ARW_OK | ARW_PUBLISH_FROZEN, ARW_CONFLICT |
| POST | `/api/v1/work-items` | pipeline | target_id, capability_id? | work_item | ARW_OK | ARW_VALIDATION_ERROR |
| GET | `/api/v1/work-items/{id}` | pipeline | — | stage, blockers | ARW_OK | ARW_NOT_FOUND |
| POST | `/api/v1/gates/{id}/decide` | gates | decision, comment | gate_decision | ARW_OK | ARW_SOD_VIOLATION, ARW_FORBIDDEN |
| POST | `/api/v1/jobs` | jobs | type, payload, work_item_id | job | ARW_ACCEPTED | ARW_CONFLICT, ARW_GATE_BLOCKED |
| GET | `/api/v1/jobs/{id}` | jobs | — | job | ARW_OK | ARW_NOT_FOUND |
| POST | `/api/v1/jobs/{id}/agent-complete` | coding | test_exit_code, logs_ref? | job | ARW_OK | ARW_AGENT_FAILED, ARW_CONFLICT |
| POST | `/api/v1/coding/jobs` | coding | work_item_id, agent_id | job | ARW_ACCEPTED | ARW_GATE_BLOCKED, ARW_SOD_VIOLATION |
| POST | `/api/v1/verify/runs` | verify | work_item_id, suite_id | run | ARW_ACCEPTED | ARW_EVAL_INCOMPLETE |
| GET | `/api/v1/verify/runs/{id}` | verify | — | report+diff | ARW_OK | ARW_VERIFY_FAILED（终态码可在 data.status） |
| POST | `/api/v1/publish` | publish | work_item_id, version | tool_registry_row | ARW_OK | ARW_GATE_BLOCKED, ARW_SOD_VIOLATION, ARW_FIDELITY_MISMATCH, ARW_EVAL_INCOMPLETE, ARW_PUBLISH_FROZEN |
| GET | `/api/v1/pool` | pool | — | published[] | ARW_OK | — |
| GET | `/api/v1/audit/events` | audit | filter | events[] | ARW_OK | — |
| POST | `/api/v1/audit/export` | audit | work_item_id, desensitize:bool | `{ package_ref, sha256 }` | ARW_OK | ARW_DESENSITIZE_REQUIRED |
| CRUD | `/api/v1/agents` | agents_registry | Agent 最小字段集 | agent | ARW_OK | ARW_VALIDATION_ERROR |
| GET/PATCH | `/api/v1/settings/sod` | platform | enabled, rules[] | sod_config | ARW_OK | ARW_FORBIDDEN |

## HITL decide 请求体（强制字段）

```json
{
  "decision": "approve|reject",
  "comment": "string",
  "seen_evidence_ids": ["..."],
  "seen_risk_class": "R0_read"
}
```

Gate 服务必须校验：拟动作、证据摘要已生成、风险等级、后果说明已写入 `gate_decisions.snapshot`（审批所见不可抵赖）。
