# Buddy v1 · mobile（手机阉割面演示）

本目录是 **同一版本 v1** 下的独立手机壳，与 PC 共用 `../mock/store`（`v2Store`）。

| 项 | 说明 |
|----|------|
| 职责 | App 结果面 + 轻任务：跟进 PC 会话/任务状态、看观测、看身份 |
| 明确不做 | 企业管理、业务拼装、重任务发起、资产库完整编辑 |
| 同步 | `mobileTab` ↔ PC `sideNavKey`/`mainPane`；任务/会话/角色/日期同源响应式 |
| 多模态 | 与 PC 同源：语音听写 Mock · 拍照/相册场景解析 · 气泡渲染 `MessageBubble` |
| 底栏 | 企业：助理·沟通·工作记录·专家·资料库·项目；个人：无工作记录/沟通弱化 |
| 抽屉 | 左上角三线打开 · 新建任务 / 本月会话 / 个人中心 |
| 挂载 | `BuddyApp.vue` 舞台右侧手机框 |
| 外框 | iPhone 13 Pro Max 逻辑比 428×926 |
| 字号 | 对齐 iOS Dynamic Type **Large** 默认：Body/Headline **17** · Title3 **20** · Subhead **15** · Footnote **13** · Caption1/2 **12/11**（[HIG Typography](https://developer.apple.com/design/human-interface-guidelines/typography) · [iosfontsizes.com](https://www.iosfontsizes.com/)） |

改数据只改 `mock/store`；改手机交互只改本目录。
