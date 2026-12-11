# 双灯塔私有化 MVP · 完整规划图（Markdown / Mermaid）

- **日期**：2026-07-23
- **配对 Canvas**：IDE 侧栏 `dual-lighthouse-mvp-plan.canvas.tsx`
- **功能真源**：`pm-1420-mvp-feature-list.md`

---

## 一眼结论

| 问 | 答 |
|----|-----|
| **干什么** | 两厂私有化上 Ax OS：钉钉报工；厂A写金蝶；厂B写内置账本；财务能对账/追/撤；行政能配置双签 |
| **怎么干** | 平台 → 钉钉入口 → 双路径并联 → Shadow≥14d → 开写结案 |
| **从哪入手** | **研发**：STU-UI + 安装包；**业务**：下周调研锁定厂B真相 |

```mermaid
flowchart TB
  subgraph START["从哪入手"]
    S1["研发：收口 STU-UI + Silo安装"]
    S2["业务：下周调研两厂系统"]
  end

  subgraph SHARED["共用层 · 两厂相同"]
    DEP["私有化 Silo<br/>API+PG+Redis"]
    CORE["L0 内核<br/>Graph/Rule/Exec/Audit"]
    STU["Studio 六步<br/>Freeze·Shadow·双签"]
    DT["钉钉 + H5 报工"]
    OPS["对账·审计·撤回台"]
  end

  subgraph FORK["分叉层"]
    A["厂A Path A<br/>金蝶 Connector"]
    B["厂B Path C<br/>builtin 账本"]
  end

  subgraph GATE["2026-11 结案"]
    GA["厂A：D1 结案"]
    GB["厂B：Shadow/UAT<br/>冲刺可 D1"]
  end

  S1 --> DEP --> CORE --> STU --> DT
  S2 --> FORK
  DT --> A
  DT --> B
  A --> OPS --> GA
  B --> OPS --> GB
```

---

## 时间轴（职责关联）

```mermaid
gantt
  title 双灯塔 MVP 倒推 2026-11
  dateFormat YYYY-MM
  axisFormat %m月

  section 平台
  STU-UI与安装包           :a1, 2026-07, 2026-08
  section 入口
  钉钉Pack与H5             :a2, 2026-08, 2026-09
  section 分叉
  厂A金蝶 / 厂B builtin    :a3, 2026-08, 2026-10
  section 开写
  厂A Shadow与D1           :a4, 2026-09, 2026-10
  厂B Shadow或D1           :a5, 2026-10, 2026-11
```

| 步 | 何时 | 干什么 | 谁负责 | 闸门 |
|----|------|--------|--------|------|
| P0 | 现在–8上 | Studio真API · 安装包 · Runbook | 平台研发 | STU-001 |
| P1 | 8月 | 钉钉 Pack · H5 闭环 | Connector+H5 | UX-001 |
| P2 | 8–9 | 金蝶真实化 ∥ builtin+编码workshop | 集成+owner | Prove |
| P3 | 9–10 | 厂A Freeze→Shadow→开写→Package | owner+admin | MVP-A D1 |
| P4 | 10–11 | 厂B Shadow/UAT（冲刺D1） | 实施+厂B | B-LITE |

---

## 角色速查

```mermaid
flowchart LR
  subgraph NonDev["非开发"]
    N1["调研锁定 Path"]
    N2["拍板推荐/冲刺"]
    N3["Freeze/双签/UAT"]
  end
  subgraph Dev["开发"]
    D1["STU-UI+安装"]
    D2["钉钉+H5"]
    D3["金蝶∥builtin"]
    D4["四Gate验收"]
  end
  N1 --> D3
  D1 --> D2 --> D3 --> D4
  N3 --> D4
```

| 角色 | 你要做的 5 件事 |
|------|-----------------|
| **非开发** | 调研厂B → 拍板档位 → 厂A备API → 厂B编码workshop → 结案签字 |
| **开发** | STU-UI+安装 → 钉钉落仓 → 金蝶∥builtin → 联调写路径 → BASE+STU+UX+(MVP-A\|B-LITE) |

---

## 明确不做

- 泛微/致远替换 · 自动财务 · 计件/APS/WMS · 数仓 · 独立App · AI自动freeze · 无Shadow开写 · 厂B称「已接ERP」
