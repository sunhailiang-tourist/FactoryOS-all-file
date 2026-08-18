/**
 * 模块：src/apps/web-admin/src/mocks/mvp-city/ai-scripts.ts
 * 作用：全节点模拟 AI 旁白/建议脚本
 * 怎么用：listAiScripts · AiCoach
 * 解决：M-07 AI 贯穿演示文案（Studio 六步 + 城市首页 + 运营脉搏）
 * 上游：types.ts
 * 下游：index.ts · AiCoach · StudioGuideBar · OpsPulsePage
 * 关联：M-06 · M-07 · plan Step4 · Step5
 */
import type { MvpAiScript } from "./types";

export const MVP_AI_SCRIPTS: readonly MvpAiScript[] = [
  {
    id: "ai-connect",
    nodeId: "connect",
    narration: "你现在该做：连接钉钉和金蝶",
    suggestion: "一键填充双系统示例",
  },
  {
    id: "ai-discover",
    nodeId: "discover",
    narration: "你现在该做：确认两边有哪些字段和单据",
    suggestion: "采用推荐资产清单",
  },
  {
    id: "ai-map",
    nodeId: "map",
    narration: "你现在该做：核对字段怎么对应",
    suggestion: "采纳 AI 建议映射",
  },
  {
    id: "ai-prove",
    nodeId: "prove",
    narration: "你现在该做：看懂证明结果并找人双签",
    suggestion: "打开证明解读并通知业务负责人",
  },
  {
    id: "ai-freeze",
    nodeId: "freeze",
    narration: "你现在该做：冻结已验证配置，禁止再乱改",
    suggestion: "确认冻结当前映射包",
  },
  {
    id: "ai-export",
    nodeId: "export",
    narration: "你现在该做：导出可复用资产包",
    suggestion: "导出到资产中枢",
  },
  {
    id: "ai-city-home",
    nodeId: "city-home",
    narration: "今天优先处理：Prove 双签卡点",
    suggestion: "打开运营脉搏并通知业务负责人",
  },
  {
    id: "ai-ops-pulse",
    nodeId: "ops-pulse",
    narration: "运营脉搏：先消卡点，再催权限",
    suggestion: "先打给张工确认金蝶凭证权限",
  },
  {
    id: "ai-asset-hub",
    nodeId: "asset-hub",
    narration: "资产中枢：把已验证包复用到新租户",
    suggestion: "选 D1 报工通病包复用到五系统客户",
  },
  {
    id: "ai-workbench",
    nodeId: "workbench",
    narration: "工作台：用当前职能跑主业务链",
    suggestion: "切换按钮/聊天/多模态完成同一次执行",
  },
] as const;
