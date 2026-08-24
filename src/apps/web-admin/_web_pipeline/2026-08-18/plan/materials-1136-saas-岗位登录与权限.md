# materials-1136-saas-岗位登录与权限

> 新功能 · 真实 SaaS 进门流（平台运营 → 租户岗位）  
> 用户确认 `材料已齐` 后：  
> `./scripts/web_gate materials --materials _web_pipeline/2026-08-18/plan/materials-1136-saas-岗位登录与权限.md`

## 1. 功能需求文案

### 问题

当前登录不是 SaaS：账号写成 `admin` 才进平台，其余全是实施顾问；五域对谁都开；RBAC 表全员同权；路由角色在启动时读死。租户侧也没有进销存 / 财务 / 行政岗位。

### 目标

1. 登录页下拉选择 **登录入口**，再区分权限  
2. **平台运营** 只管租户开通与治理  
3. **租户** 按岗位进入：进销存、财务、行政  
4. 页面按权限裁剪，直达无权限 URL 进不去  

### Overlay 约束（必须）

Ax OS **不替代** 金蝶/WMS/OA 账本。三岗位是执行 Overlay（确认、对账、待办闭环），不是进销存软件。

## 2. 需求资料

| 类型 | 路径 |
|------|------|
| PM 诊断 | `_web_pipeline/2026-08-18/pm/pm-1136-saas-identity-diagnosis.md` |
| 功能树 | `_web_pipeline/2026-08-18/pm/pm-1136-saas-identity-feature-tree.md` |
| AC 草案 | `_web_pipeline/2026-08-18/pm/pm-1136-saas-identity-ac-draft.md` |
| 白皮书 | `docs/设计/Ax-OS-平台定位与战略白皮书-v1.0.md` §2 不是 ERP |

## 3. 补充追问（请回复；无回复则按默认）

1. **下拉是否包含「实施接入」？** 默认 **要**（否则进不了 Studio）。  
2. **平台超管进入租户** 是「巡视只读」还是「可切换成该租户岗位操作」？默认 **巡视只读**。  
3. **进销存落地页** 默认工作台主链；若你要先看全景 KPI 再说。
