# PM AC 草案：SaaS 身份与岗位权限

- **日期**：2026-08-18
- **用途**：供 WebDev 誊入下一份 plan；不替代 `web_gate plan`

| 草案 ID | 标题 | 验证 |
|---------|------|------|
| S-01 | 登录卡有「登录入口」下拉：平台运营 / 进销存 / 财务 / 行政（+实施接入若保留） | RTL |
| S-02 | 选平台运营：租户 ID 禁用；登录进 `/platform/tenants`；侧栏只有「平台治理」 | RTL + e2e |
| S-03 | 选进销存且填租户：进工作台；侧栏无产业连接/资产/平台治理；主链=库存差异确认 | RTL |
| S-04 | 选财务：进 `/city/pulse`；侧栏无 Studio/平台治理 | RTL |
| S-05 | 选行政：进工作台；主链=钉钉待办闭环 | RTL |
| S-06 | 无权限 URL 直达被挡（如财务打开 `/studio/connect`） | RTL |
| S-07 | 登录写入 `mvp-session` **且** `setActorContext`；刷新前导航已按新角色裁剪 | RTL |
| S-08 | 平台「进入租户」顶栏巡视条；角色仍为 platform_admin | RTL |
| S-09 | 不出现库存台账/总账/人事档案页面与「ERP 已成功」文案 | 源码哨兵 |

## 红线

| 红线 | 负向点 |
|------|--------|
| Overlay | 禁止新做 ERP 单据 CRUD 页 |
| 五域名 | 禁止把侧栏五项改成进销存/财务/行政 |
| R-WEB-02 | 不写 server / h5 |
| 登录 1:1 | 只允许增加身份下拉，不改成 login.html |

## 建议 Step

1. 登录入口下拉 + resolveLoginDestination 按入口（修 setActorContext）
2. 权限矩阵 + AX_NAV/路由按角色裁剪 + 直达拦截
3. 三岗位工作台主链 + 平台巡视条
