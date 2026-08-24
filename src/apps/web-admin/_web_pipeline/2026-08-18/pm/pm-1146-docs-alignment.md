# 文档对账：你的要求 × `docs/文档` 真源（未跑偏确认）

- **日期**：2026-08-18
- **通读**：索引 · ADR-000/004/008 · Studio 规格 · STU-001 · UI-FIRST · PLATFORM-FIRST · Playbook · 多租户 · 模块包 · Blueprint · 白皮书 §7 · INTEGRATION-CHAIN · MVP-001
- **结论**：**你的口径与工程真源一致**；上一版「进销存岗位下拉」才是跑偏，已作废。

## 1. 项目到底要做成什么

文档钉死的一句话（ADR-000 P-01/P-02 + UI-FIRST）：

> FactoryOS 是 ERP/MES **之上**的受控执行 Overlay。对外实施主路径 = **Integration Studio（浏览器）**。不换账本、不靠改 Git。第二家靠 **Package import** 变快。

当前执行阶段（PLATFORM-FIRST **Locked**）：**阶段 1b** = 把 Studio 六步在 web-admin 走成可演示的 SaaS 配置平面。**禁止**抢跑 h5-worker、哈森生产开写、进销存软件。

## 2. 你的话 ↔ 文档原句

| 你的要求 | 文档真源 | 判定 |
|----------|----------|------|
| 实施 = SaaS 平台管理人员 | UI-FIRST §四：实施/IT/平台管理员 → **同一** `web-admin / Studio`；STU-01「实施顾问仅 Studio+浏览器 onboard」 | **同人、同一入口**。另有 `platform`=FactoryOS **研发**（Cursor/gate），不对客户。登录不要拆「平台运营 vs 实施」 |
| 先 API 识别系统 | Studio **Discover**：上传 OpenAPI/Blueprint，列 CMV 动词；Connect 只做 ping/凭证 | **接入 = Connect + Discover** |
| 再形成业务链路 | Map 字段映射 + Graph 工作坊 + **G-FREEZE**；Playbook G-MAP→G-GRAPH-DRAFT→G-FREEZE | **管理/链路 = Map + Freeze（+ Prove 影子）** |
| 再沉淀数字资产策略 | **Export Implementation Package**（STU-06）；Pack = 可授权复制单元；D1/D2 必须 export | **沉淀 = Export + Hub 包** |
| 再复用、再进客户 | STU-07 import 第二家；白皮书「第一家考古 Export，第二家 Import」；进入运行面/报工属阶段 2–3 | **复用 = Import/资产中枢**；**进入客户 = 该租户运行面（本期 web 工作台占位，报工 H5 后置）** |
| 优雅的接入·管理·沉淀·复用 | 白皮书 7.5 五域职能：接=产业连接 · 管=运营与合规 · 复制=资产与复制 · SaaS=平台治理 | **侧栏五域名锁死**；**作业顺序**用首页讲，不把侧栏改成四个新名字 |
| 租户进入是岗位操作 | 终端工人/主管 = `h5-worker`（阶段 2）；web 上业务负责人 freeze/UAT；operator **无 Studio**（STU-09） | **进入客户 = 干活，不是只读参观**。岗位≠进销存；首条垂直是 **报工**（MVP-001），且后置于平台作业流 |
| 先不做进销存 | ADR-000 P-09：禁止自动财务/无确认库存调整；P-02 不替换 ERP 账本 | **禁止做进销存/财务/行政模块** |

## 3. 作业流怎么落在现有五域（不改名）

```text
你要的时间序：  接入 → 管理 → 沉淀 → 复用 → 进入客户

Studio 六步：    Connect/Discover → Map/Prove/Freeze → Export
五域工位：      产业连接              运营与合规         资产与复制     平台治理→制造全景/工作台
```

- **平台管理登录**：首页必须是这条作业流（当前做到哪一步、下一步点哪），不是等权 KPI 四宫格。
- **租户企业登录**：无 Studio、无 Pack 复用、无开通租户；只见运行面。
- 六步英文名 **禁止改**。

## 4. 若做成这些就是跑偏（文档红线）

| 跑偏 | 为什么 |
|------|--------|
| 登录下拉进销存/财务/行政 | 把 Overlay 做成 ERP；P-09 |
| 侧栏改成「接入/管理/沉淀/复用」废掉五域 | 白皮书 7.5 / PM-GATES IA 锁死 |
| 平台运营登录看不到 Studio | 实施主路径被拆没；STU-R1 |
| 用改 YAML / CLI 当客户接入 | STU-R2/R4、UI-FIRST U1 |
| 现在做 h5 报工或哈森开写 | PLATFORM-FIRST 阶段 1 禁止 |
| 首页当 MES 驾驶舱 | `ax-os-home-dashboard` 已废止为五域真源 |

## 5. 现状代码相对文档的缺口（只记，未改 src）

1. 登录未按「平台管理 / 租户企业」分权；RBAC 启动时读死 integrator。  
2. 制造全景仍是演示四宫格，**不是作业流驾驶舱**。  
3. Studio 仍偏 MSW 演示，阶段 1b 真源是 **真 API + STU-001**（可分步：先作业流 IA，再接真 API）。  
4. `figma_make_demo/` 未登记，harness 红——与本需求无关，勿写入结构清单。

## 6. 建议本轮只做（阶段 1b · 配置平面）

1. 登录下拉：平台管理 | 租户企业  
2. 平台首页：五步作业流（点进现有 Studio / Hub / 租户页）  
3. 租户登录裁剪导航  
4. 「进入客户」→ 该租户工作台（操作）  
5. 不写进销存、不写 H5、不改六步名
