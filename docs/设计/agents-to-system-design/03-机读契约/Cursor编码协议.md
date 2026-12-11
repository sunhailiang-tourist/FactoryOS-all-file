# Coding Agent 协议：Cursor 默认适配器（v0.2.1 → 幂等对齐修订）

**目的**：消除「Cursor 占位」歧义，使 CodingAgentPort 可估、可测、可替换。  
**权威对齐**：`01-产品说明/产品规格-现行-v0.2.1` §D · `02-技术架构/架构说明书-现行-v1.1`。

## 1. 端口（不变）

```
plan(capability, evidence) -> AgentPlan
implement(plan) -> ArtifactRef
status(job_id) -> AgentJobStatus
cancel(job_id) -> void
```

架构 Port 名称：`CodingAgentPort`；**禁止**再定义单方法「一键 run」作为正式端口。

## 2. 工件约定（磁盘契约）

**唯一根（workspace root）**：配置项 `ARW_WORKSPACE_ROOT`，默认  
`docs/设计/agents-to-system-design/apps/workspace/`。  
下列路径均相对该根（与架构 Meta 存相对路径一致）：

```
pool/<capability_id>/v<semver>/
  capability.json          # 已人审版本
  agent_plan.md            # plan() 产出
  IMPLEMENT.md             # 模式 A 提示包
  code/                    # implement() 唯一允许写入区
  tests/
  agent_job.json           # 状态机文件
```

`agent_job.json` 最小字段：

```json
{
  "job_id": "uuid",
  "capability_id": "sales.lookup_deal_price",
  "version": "0.1.0",
  "stage": "implement",
  "status": "queued|running|succeeded|failed|cancelled",
  "adapter": "cursor",
  "idempotency_key": "<job_id>:<stage>",
  "updated_at": "ISO-8601",
  "error_code": null,
  "artifact_ref": "pool/.../code"
}
```

## 3. Cursor 适配器行为（Must = 模式 A）

| 步骤 | 行为 |
|------|------|
| plan | Service 根据 capability+evidence 生成 `agent_plan.md`；`status=queued` |
| implement | **模式 A**：写入 `IMPLEMENT.md`；Job `running`；操作者在 Cursor 打开 workspace 实现；完成后 `POST /api/v1/jobs/{id}/agent-complete`（校验测试退出码）→ `succeeded/failed` |
| implement | **模式 B（Should）**：外部 runner CLI；失败 `ARW_AGENT_FAILED` |
| status | 读 `agent_job.json` + Meta `jobs` |
| cancel | 仅 `queued|running` → `cancelled` |

## 4. 幂等（与 v0.2.1 §D 完全一致）

- 键：`idempotency_key = job_id + ":" + stage`  
- **queued / running / failed**：同键不新建产物目录；返回或续跑原 Job  
- **succeeded**：同键再提交 → **`ARW_CONFLICT`**（除非 `force=true` 且角色=`admin`）  
- HTTP 头 `Idempotency-Key`：客户端幂等键；服务端创建 Job 时生成 `job_id`，并持久化映射 `client_idem_key → job_id`；业务幂等仍以 `job_id:stage` 为准  

## 5. 完成判定

Given Job=`running`，When 约定测试（如 `pytest pool/.../tests -q`）退出码 0，Then `succeeded` 且 `artifact_ref`→`code/`。  
否则 → `ARW_AGENT_FAILED`。

## 6. 替换其它 AI

实现同一端口 + 同一目录契约即可登记 `CODING_AGENT_REGISTRY`；管道 Service 不改。
