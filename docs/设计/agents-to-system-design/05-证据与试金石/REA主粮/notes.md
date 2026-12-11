# 业务链锁定（须人工填写）

- 系统：金蝶 K3Cloud Web
- WEB_URL：（见本地 .env，勿把密码写进本文件）
- 要拆的菜单路径：
  - 中心/模块：
  - 单据或查询名：
  - 关键按钮/字段：
- 客户端/站点版本（若页面有显示）：
- HAR 文件名：`har/____________.har`
- 书面授权：□ 已具备（路径/说明：）

## 业务路径（2026-10-20 实抓）

- 系统：金蝶云星空 HTML5 主控台（上海光梭未来）
- 入口：主控台菜单 → **销售管理**
- 试金石相关菜单（已点开导航）：
  1. **最新价格查询**
  2. **价格综合查询**
  3. **销售价格分析表**
  4. **销售订单列表**（成交价落库对照候选）
- 证据：
  - `har/价格查询-导航抓取.har`
  - `captures/price-query-open.json`
  - `captures/console-home-live.png`
- 说明：全文搜索「成交价」无独立菜单项；成交价回查应对齐「最新价格查询 / 价格综合查询 / 销售订单」链路。

## 表单实开（2026-10-20）

- 菜单：主控台 → 销售管理 → 价格管理 → **最新价格查询**
- **FormId**：`SAL_QueryLatestPrice`
- 界面字段（可见标签）：价格使用组织、客户、客户类别、物料、币别、物料编码/名称、价格系数、计价单位、单价、生效/失效日期等
- 工具按钮：搜索 / 确定
- 证据：
  - `har/成交价回查.har`
  - `captures/最新价格查询-*.png`
  - `captures/SAL_QueryLatestPrice-*.json`

### 查询接口实抓

- 端点：`.../DynamicFormService.Call.common.kdsvc`
- 动作：`ButtonClick` / `FBUTTONSEARCH`（界面「查找」）
- 明细实体：`FSALEPRICEDETAILENTITY`
- 结果字段键（样例）：``
- 本次无过滤条件 → `rowcount=0`（契约已齐，待补带物料/客户的黄金样例）

### 查询接口实抓（补全）

- 端点：`DynamicFormService.Call.common.kdsvc`
- `forminfo.scope` = `SAL_QueryLatestPrice`
- 动作：`ButtonClick` → `FBUTTONSEARCH`（查找）
- 明细：`FSALEPRICEDETAILENTITY`（pagerows=200）
- 字段键：
- HAR：`har/成交价回查.har`

## 待自动填表验证

- 候选：`captures/golden-fill-candidates.json`（来自 `验收样例/05_order_price_gold.json`）
- 流程：登录调试 Chrome → 打开最新价格查询 → Agent 填物料/客户 → 查找 → HAR 与黄金价对照

## 自动填表/对照（2026-10-21）

- 能：`FormManager.ShowClientDynamicForm('SAL_QueryLatestPrice')` 打开表单；可自动填物料/客户并点查找。
- 发现：该表单查的是**价目表最新价**，黄金样例成交价组合返回 `rowcount=0`。
- 成交价对照应走 `SAL_SaleOrder` + `ExecuteBillQuery`（会话 Cookie 可用）。
- 证据：`captures/auto-fill-webapi-validation.json` · `har/成交价回查-黄金填表.har`
