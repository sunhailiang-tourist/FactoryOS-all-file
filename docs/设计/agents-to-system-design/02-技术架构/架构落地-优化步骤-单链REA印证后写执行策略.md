# 架构落地 · 优化步骤 — 单链 REA 印证后再写执行策略

**状态**：已确认并落地（2026-10-23）。  
**只改一件事**：一条最小闭环的逆向，先拆这条点名的 HAR，再和黄金对照核对。对不上不写执行策略，也不写能力草稿。本版不写执行代码。

审核时改了两处原稿，避免写错：

- 不改 `collect_behavior`。它还被证据 Job 使用。逆向单独调用 `confirm_har_with_rea`。
- 成交价点名文件是 `har/成交价回查-销售订单列表.har`。笔记里先写的 `成交价回查.har` 是 `SAL_QueryLatestPrice`。销售订单列表这份录包的字段是 `FSaleOrderEntry_*`，和黄金对照的 `FMaterialId.FNumber` 不一致，所以这一条现在必须停，不能写出执行策略。

关联且本文件不改写的真源：

- [`架构落地-优化步骤-真逆向Job增强.md`](./架构落地-优化步骤-真逆向Job增强.md)
- [`架构落地-优化步骤-逆向带入流程图参考.md`](./架构落地-优化步骤-逆向带入流程图参考.md)
- [`../00-开工入口/终局路径-逆向可隆到AI可调用.md`](../00-开工入口/终局路径-逆向可隆到AI可调用.md)

## 1. 成本与影响

成本中等。改动集中在逆向取证这一段，不重做预核、待命、流程图和开工门禁。

影响大的是点「逆向」之后的产物：现在缺材料也会落一份缺口清单；调整后对不上就停，不再往下写策略。影响小的是点逆向之前的流程，那些规则保持不动。

不把执行代码塞进本版。代码要等执行策略写出来再另开，避免这一版变成重写平台。

## 2. 要守住的现有思路

一次只做一条已经定好的功能。成交价是一条，最新价格查询是另一条，不能顺手带上。

开工条件不变：功能叶、`lifecycle=standby`、已勾闭环、有动词、`sop_ready` 或 `rea_reachable`。

流程图仍只是参考。`is_injectable` 的条件不变。人改过图仍先问再带。

## 3. 现状（锁定）

| 位置 | 现在的行为 |
|---|---|
| `reverse_jobs.py` `_find_matching_har` | 在 `REA主粮/har/*.har` 共 9 个文件里，按文件名或前 200KB 是否出现 FormId 来碰 |
| `adapters/rea/__init__.py` `collect_behavior` | 本地数 HAR 条目；若本机有 `rea`，只执行 `rea --help` 并把帮助文本存下 |
| `reverse_jobs.py` 真源段 | 写 `source_adjudication.json`，`authoritative` 为空。不读 `captures/成交价-黄金三联对照.json` |
| 黄金段 | 节点上的样例只复制。固定追加 `gold_verify_not_run`。现场 8 条 Job 都停在 `r1_evidence_skeleton`，核对文件 0 份 |
| `advance_reverse_job` | 样例条数 ≥ 3 就写 `capability.draft.json`。不要求字段已经对上 |

成交价材料已经在盘上，但没进入这条核对：`har/成交价回查-销售订单.har`、`har/成交价回查-黄金填表.har`、`captures/成交价-黄金三联对照.json`。三联对照里的真源是 `SAL_SaleOrder` 加 `ExecuteBillQuery`，字段是 `FBillNo,FDate,FMaterialId.FNumber,FPrice,FTaxPrice,FQty,FCustId.FNumber`，样例 3 条且价格已对上。笔记里写明 `SAL_QueryLatestPrice` 查的是最新价，不能当成成交价。

## 4. 调整后的步骤

只处理当前这一条。材料清单写在这条自己的笔记里，不扫描无关 HAR。

1. 锁定。动词、边界、禁止项以这条笔记为准。成交价的禁止项是 `SAL_QueryLatestPrice`。
2. REA 拆开。只读这条点名的 HAR。用 REA 的 HAR 检查取出端点、FormId、字段和调用顺序。`rea --help` 不再算拆开。REA 不可用就显式失败，不把本地数条目当成 REA 已完成。
3. 比对。拆出的 FormId、端点、字段去对 `成交价-黄金三联对照.json`，以及笔记里的禁止项。FormId 不一致、字段对不上、或命中禁止项，就停。
4. 证据充足。上面三项一致，才允许写执行策略。不一致不写。
5. 执行策略。一份文档写清：输入、调用顺序、查询还是落库、禁止调用什么、证据文件路径。证据笔记只留底稿。
6. 本版停在这里。不写 `代码包/` 里的执行代码，也不因样例够 3 条就写能力草稿。

## 5. 落点

| 文件 | 改什么 |
|---|---|
| `adapters/rea/__init__.py` | 去掉 `rea --help`。改为对指定 HAR 做 REA 检查，抽出端点、FormId、字段 |
| `reverse_jobs.py` `_find_matching_har` | 不再扫全部 HAR。只打开这条笔记点名的文件 |
| `reverse_jobs.py` 真源与黄金段 | 读三联对照做字段比对。不一致写入停机原因，不写执行策略 |
| `advance_reverse_job` | 没有「比对通过」标记时，禁止写 `capability.draft.json` |
| 执行策略文件 | 新文件，放在该 Job 的证据目录，文件名 `执行策略.md` |
| 前端抽屉 | 只增加比对结果的一句说明。不新做页面 |

## 6. 明确不改

- 预核、升待命、闭环和动词门禁
- `is_injectable`、流程图带入规则、人改过先问
- 全站抓取
- 在活库上点保存、提交、审核
- 本版不实现执行代码，不注册 Agent

## 7. 验收

核对规则通用：FormId、端点、字段一律从本条黄金对照读取；禁止表单从 `{动词}.chain.json` 读取。代码不写死任何接口名。

点名 HAR 与本条黄金对照的 FormId / 端点 / 字段不一致 → 停，没有 `执行策略.md`，也没有能力草稿。命中禁止表单 → 停。对照文件缺 `endpoint` → 停。三者一致且 `rea inspect-web-network-capture` 确认了对照里的 FormId 与端点 → 才写 `执行策略.md`。本机没有 `rea` 时，不一致仍按字段/端点停；一致但没有 `rea` 时停在未确认。
