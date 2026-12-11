# adapters/rea

ReaPort 真实现。主粮=HAR；CLI 可选增强。无 HAR 且无 CLI → 显式 ARW_UPSTREAM_TIMEOUT，禁止 Stub 成功。

## Web-REA 编排（通用最强 · 默认 on · 全档 L0–L5）

| 模块 | 职责 |
|------|------|
| `web_rea_config.py` | 默认 **enabled=True** · **tiers=L0–L5**；可用 env/项目文件关闸或收窄 |
| `web_orchestrate.py` | R1 旁路编排；**plan 驱动单 op**；写 `R1/web_rea/v1/**` + 投影 `unit_bindings.json` |
| `scenario_contract.py` | §13.E1 强 scenario（connect+target_id / response_body / limits；禁 text locator） |
| `scenario_cli_wire.py` | CLI 出站消毒（顶栏白名单；prior_hints 禁止入线缆） |
| `evidence_refs.py` | Evidence 引用归一 + limitations |
| `har_inventory.py` | §13.E2 HAR method×path-template 库存（不定案 binding） |
| `agentenv_bridge.py` | §13.E3 AgentEnv；无 body → skipped |

真源：`REA-平台通用逆向闭环-功能开发技术文档` **FD-v1.2.2**。

关闸（回退旧行为）示例：

```bash
export ARW_WEB_REA_ENABLED=0
```

或项目文件：`工作区-workspace/meta/web_rea/{project_id}.json` → `{"enabled": false}`。

收窄档位：`export ARW_WEB_REA_TIERS=L0,L1,L5`

`vendor` 默认空（任意 Web 零耦合）。厂商开单（如金蝶 FormManager）仍走 `capture_scenario` 双轨，须显式 `vendor` 才注入插件逻辑。
