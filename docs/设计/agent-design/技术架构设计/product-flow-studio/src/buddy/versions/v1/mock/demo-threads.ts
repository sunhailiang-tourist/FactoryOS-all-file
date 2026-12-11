/**
 * 今日完整演示会话 — 按岗位包硬隔离（切换岗位 = 切换系统宇宙）
 */
import type { JobPack, Thread } from './types'
import { ago, atToday, demoDayLabel } from './demo-time'
import { mockImageDataUrl } from './demo-media'

export const DEFAULT_ACTIVE_THREAD_ID = 'th-wh-inbound'

const PO_TODAY = 'PO-2026-0922-A17'

function m(
  id: string,
  role: 'user' | 'assistant',
  text: string,
  at: number,
  extra?: Partial<import('./types').ChatMessage>,
) {
  return { id, role, text, at, ...extra }
}

function dayTag() {
  return demoDayLabel().replace(/-/g, '')
}

/** —— 仓储 WMS —— */
const thWhInbound: Thread = {
  id: 'th-wh-inbound',
  jobPack: 'warehouse',
  title: '入库 · 华通五金 A-17',
  updatedAt: ago({ minutes: 8 }),
  messages: [
    m(
      'm-in-0',
      'assistant',
      `早上好，张仓管。今日（${demoDayLabel()}）仓储待办：到货入库、紧急补料、B 区盘点。拍照单据或点「入库」即可。`,
      atToday(8, 35),
    ),
    m(
      'm-in-1',
      'user',
      `识别到采购单号 ${PO_TODAY} · 金额 ¥12,480 · 供应商 华通五金 · 物料 铜排批次 A-17`,
      atToday(9, 2),
      { modality: 'image', imageSource: 'camera', imageUrl: mockImageDataUrl('receipt') },
    ),
    m(
      'm-in-2',
      'assistant',
      `已解析采购单 ${PO_TODAY}。下一步按 WMS 入库 SOP 扫码收货。`,
      atToday(9, 2) + 4000,
    ),
    m(
      'm-in-3',
      'user',
      '按这张采购单办铜排入库，三托已扫码',
      atToday(9, 8),
      { modality: 'voice', voiceSec: 3.6 },
    ),
    m(
      'm-in-4',
      'assistant',
      '已匹配 WMS 入库策略。\n· 收货 3 托 · 差异 0\n· 任务「供应商到货入库 · 批次 A-17」→ **待陈主管审批**\n\n财务/车间单据本系统不可见（岗位包隔离）。',
      atToday(9, 8) + 6000,
    ),
    m('m-in-5', 'user', '我卡着的审批有哪些', atToday(9, 22)),
    m(
      'm-in-6',
      'assistant',
      '仓储侧审批中：\n· 供应商到货入库 · 批次 A-17 〔待 陈主管〕\n· 紧急补料出库 · 线边仓 〔待 陈主管〕',
      ago({ minutes: 8 }),
    ),
  ],
}

const thWhOutbound: Thread = {
  id: 'th-wh-outbound',
  jobPack: 'warehouse',
  title: '出库 · SO-8841 已结案',
  updatedAt: ago({ hours: 2 }),
  messages: [
    m('m-out-0', 'user', '办理出库 SO-8841', atToday(8, 5)),
    m(
      'm-out-1',
      'assistant',
      `已完成出库过账。\n账本：OUT-${dayTag()}-008 · SO-8841`,
      ago({ hours: 2 }),
    ),
  ],
}

const thWhCount: Thread = {
  id: 'th-wh-count',
  jobPack: 'warehouse',
  title: '盘点 · B 区进行中',
  updatedAt: ago({ minutes: 25 }),
  messages: [
    m('m-ct-0', 'user', '开始库位盘点 B 区', atToday(10, 5)),
    m(
      'm-ct-1',
      'assistant',
      '任务「库位盘点 · B 区」执行中 · 42/120 库位。',
      ago({ minutes: 25 }),
    ),
  ],
}

/** —— 车间 MES —— */
const thWsBoard: Thread = {
  id: 'th-ws-board',
  jobPack: 'workshop',
  title: '看板 · 二号线异常',
  updatedAt: ago({ hours: 1 }),
  messages: [
    m(
      'm-bd-0',
      'user',
      '识别到产线看板：二号线 · 计划 200 · 完成 148 · 异常 2',
      atToday(11, 0),
      { modality: 'image', imageSource: 'camera', imageUrl: mockImageDataUrl('board') },
    ),
    m(
      'm-bd-1',
      'assistant',
      '已解析 MES 看板。\n· 对应「产线异常上报 · 线体 3」审批中\n\n仓储入库单、财务报销本包不可见。',
      atToday(11, 1),
    ),
    m('m-bd-2', 'user', '我卡着的审批', atToday(11, 15)),
    m(
      'm-bd-3',
      'assistant',
      '车间侧审批中：\n· 产线异常上报 · 线体 3 〔待 郑班长〕\n· 能耗异常复核 · 空压站 〔待 王车间〕',
      ago({ hours: 1 }),
    ),
  ],
}

const thWsReport: Thread = {
  id: 'th-ws-report',
  jobPack: 'workshop',
  title: '报工 · WO-5521',
  updatedAt: ago({ minutes: 30 }),
  messages: [
    m('m-rp-0', 'user', '按工单报工 WO-5521', atToday(10, 40)),
    m(
      'm-rp-1',
      'assistant',
      '已开报工引导。待确认良品数与班次（waiting_user）。',
      ago({ minutes: 30 }),
    ),
  ],
}

/** —— 财务 —— */
const thFinExpense: Thread = {
  id: 'th-fin-expense',
  jobPack: 'finance',
  title: '报销 · 差旅待批',
  updatedAt: ago({ minutes: 45 }),
  messages: [
    m(
      'm-fn-0',
      'assistant',
      '李财务，今日财务：报销待批 · 银行对账进行中。车间/仓储业务单不在本系统。',
      atToday(9, 0),
    ),
    m('m-fn-1', 'user', '提交差旅报销单', atToday(9, 40)),
    m(
      'm-fn-2',
      'assistant',
      '发票 OCR 通过 · **待钱经理审批**（超 3 千规则）。',
      ago({ minutes: 45 }),
    ),
  ],
}

const thFinBank: Thread = {
  id: 'th-fin-bank',
  jobPack: 'finance',
  title: '对账 · 基本户',
  updatedAt: ago({ minutes: 22 }),
  messages: [
    m('m-fb-0', 'user', '完成银行对账基本户', atToday(10, 10)),
    m(
      'm-fb-1',
      'assistant',
      '未达账项 3 笔核对中（执行中）。',
      ago({ minutes: 22 }),
    ),
  ],
}

/** —— 行政 OA —— */
const thOaLeave: Thread = {
  id: 'th-oa-leave',
  jobPack: 'admin_oa',
  title: '请假 · 年假审批中',
  updatedAt: ago({ minutes: 12 }),
  messages: [
    m('m-oa-0', 'user', '提交年假 2 天', atToday(9, 20)),
    m(
      'm-oa-1',
      'assistant',
      'OA 请假单组装中 · 校验假期余额（执行中）。生产报工/入库单不可见。',
      ago({ minutes: 12 }),
    ),
  ],
}

const thOaVisit: Thread = {
  id: 'th-oa-visit',
  jobPack: 'admin_oa',
  title: '访客 · 验厂团待批',
  updatedAt: ago({ minutes: 26 }),
  messages: [
    m('m-ov-0', 'user', '访客接待验厂团 6 人', atToday(9, 50)),
    m(
      'm-ov-1',
      'assistant',
      '通行证申请 → **待赵行政确认**。',
      ago({ minutes: 26 }),
    ),
  ],
}

/** —— 通用办公（个人/通用岗） —— */
const thGenNote: Thread = {
  id: 'th-gen-note',
  jobPack: 'general',
  title: '纪要 · 评审待办',
  updatedAt: ago({ hours: 3 }),
  messages: [
    m('m-gn-0', 'user', '整理今天评审会议纪要', atToday(8, 0)),
    m(
      'm-gn-1',
      'assistant',
      '纪要已落资料库 · 待办 4 条。企业 WMS/MES/财务单据不在通用包。',
      ago({ hours: 3 }),
    ),
  ],
}

const thGenMeet: Thread = {
  id: 'th-gen-meet',
  jobPack: 'general',
  title: '日程 · 明天下午评审',
  updatedAt: ago({ minutes: 55 }),
  messages: [
    m('m-gm-0', 'user', '安排明天下午评审会议', atToday(10, 0)),
    m(
      'm-gm-1',
      'assistant',
      '候选时段 2 个 · 待你选定会议室。',
      ago({ minutes: 55 }),
    ),
  ],
}

export const SEED_THREADS: Thread[] = [
  thWhInbound,
  thWhOutbound,
  thWhCount,
  thWsBoard,
  thWsReport,
  thFinExpense,
  thFinBank,
  thOaLeave,
  thOaVisit,
  thGenNote,
  thGenMeet,
]

/** 各岗位包默认打开的会话 */
export const DEFAULT_THREAD_BY_JOB: Record<JobPack, string> = {
  warehouse: 'th-wh-inbound',
  workshop: 'th-ws-board',
  finance: 'th-fin-expense',
  admin_oa: 'th-oa-leave',
  general: 'th-gen-note',
}
