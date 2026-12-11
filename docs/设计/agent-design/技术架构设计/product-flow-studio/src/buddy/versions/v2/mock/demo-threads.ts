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

function syncProgress(
  id: string,
  matterTitle: string,
  locator: string,
  status: string,
  at: number,
) {
  const groupTitle = locator.match(/协同群「([^」]+)」/)?.[1] ?? matterTitle
  return m(
    id,
    'assistant',
    [
      '【协同进度同步 · 自动】',
      `协同群：${groupTitle}`,
      `工作记录：${matterTitle}`,
      `定位：${locator}`,
      `当前：${status}`,
      '',
      `（AI 已感知协同进度 · 协同群「${groupTitle}」）`,
    ].join('\n'),
    at,
  )
}

function dayTag() {
  return demoDayLabel().replace(/-/g, '')
}

/**
 * P6/P7：同一助理线程禁止消息 at 倒流。
 * 根因是 atToday(墙钟) 与 ago(相对 DEMO_NOW) 混用；按数组序强制单调，间隔 ≥1s。
 */
function enforceThreadMessageTimeMono(threads: Thread[]) {
  for (const th of threads) {
    let prev = Number.NEGATIVE_INFINITY
    for (const msg of th.messages) {
      if (msg.at <= prev) msg.at = prev + 1_000
      prev = msg.at
    }
    const last = th.messages[th.messages.length - 1]
    if (last && th.updatedAt < last.at) th.updatedAt = last.at
  }
}

/** —— 仓储 WMS —— */
const thWhInbound: Thread = {
  id: 'th-wh-inbound',
  jobPack: 'warehouse',
  title: '入库 · 华通五金 A-17',
  updatedAt: ago({ minutes: 3 }),
  messages: [
    m(
      'm-in-0',
      'assistant',
      `早上好，张仓管。今日（${demoDayLabel()}）本会话只办到货入库。拍采购单或说扫码即可。\n退货超时、容器冷静期不在本会话，请打开对应助理或沟通列表。`,
      ago({ minutes: 95 }),
    ),
    m(
      'm-in-1',
      'user',
      `识别到采购单号 ${PO_TODAY} · 金额 ¥12,480 · 供应商 华通五金 · 物料 铜排批次 A-17`,
      ago({ minutes: 90 }),
      { modality: 'image', imageSource: 'camera', imageUrl: mockImageDataUrl('receipt') },
    ),
    m(
      'm-in-2',
      'assistant',
      `已解析采购单 ${PO_TODAY}。下一步按 WMS 入库 SOP 扫码收货。`,
      ago({ minutes: 89 }),
    ),
    m(
      'm-in-3',
      'user',
      '按这张采购单办铜排入库，三托已扫码',
      ago({ minutes: 85 }),
      { modality: 'voice', voiceSec: 3.6 },
    ),
    m(
      'm-in-4',
      'assistant',
      '已匹配 WMS 入库策略。\n· 收货 3 托 · 差异 0\n· 任务「入库 · 华通五金 A-17 · AI推动」→ **待陈主管审批**\n\n财务/车间单据本系统不可见（岗位包隔离）。',
      ago({ minutes: 84 }),
    ),
    m('m-in-5', 'user', '我卡着的审批有哪些', ago({ minutes: 80 })),
    m(
      'm-in-6',
      'assistant',
      '仓储侧：入库 · 华通五金 A-17 · AI推动 卡在陈主管（超 5 万双签）约 3 小时。AI 无法代签。问不平：建议锁事锁人，由你决定要不要接受建议建群；接受后我再主持催办。',
      ago({ minutes: 78 }),
      {
        collabSuggest: {
          matterId: 'tk-wh-01',
          matterTitle: '入库 · 华通五金 A-17 · AI推动',
          diagnosis:
            '事项成立：入库任务卡在「陈主管」审批节点（规则：超 5 万双签）。扫码完成，质检结论页可能缺失。AI 不能代签。尚未建群。',
          question: '@陈主管 是否缺质检附件？预计何时完成审批？',
          stakeholderIds: ['c-chen', 'c-zhao'],
          preferredKind: 'group',
          actionMode: 'create',
          groupTitle: '入库 · 华通五金 A-17 · AI推动',
          ctaLabel: '接受建议并建群',
          assistantThreadId: 'th-wh-inbound',
          originCaptureMsgId: 'm-in-1',
          originAssistantMsgId: 'm-in-6',
          originLocator:
            '助理「入库 · 华通五金 A-17」入诊 #m-in-1 · 诊断 #m-in-6 · 数据源 采购单拍照 PO-2026-0922-A17 · 工作记录 tk-wh-01 · 待当事人接受建议后建群',
        },
      },
    ),
    m(
      'm-in-urgent-cap',
      'user',
      '线边仓缺铜排，要紧急出库 1 托',
      ago({ minutes: 22 }),
      { modality: 'voice', voiceSec: 2.4 },
    ),
    m(
      'm-in-urgent',
      'assistant',
      '紧急补料出库已拣货，卡在陈主管放行。AI 不能代签。问不平：建议锁事锁人，由你接受后我再主持催办。',
      ago({ minutes: 20 }),
      {
        collabSuggest: {
          matterId: 'tk-wh-05',
          matterTitle: '紧急补料 · AI推动',
          diagnosis: '紧急出库须主管确认。AI 不能代签。尚未建群。',
          question: '@陈主管 可否放行线边 1 托？',
          stakeholderIds: ['c-chen', 'c-wang'],
          preferredKind: 'group',
          actionMode: 'create',
          groupTitle: '紧急补料 · AI推动',
          ctaLabel: '接受建议并建群',
          assistantThreadId: 'th-wh-inbound',
          originCaptureMsgId: 'm-in-urgent-cap',
          originAssistantMsgId: 'm-in-urgent',
          originLocator:
            '助理「入库 · 华通五金 A-17」入诊 #m-in-urgent-cap · 诊断 #m-in-urgent · 数据源 线边紧急出库指令 · 工作记录 tk-wh-05 · 待当事人接受建议后建群',
        },
      },
    ),
    m(
      'm-in-b09',
      'assistant',
      [
        '任务「不良品隔离 · 批次 B-09」待你确认。',
        '待办：补充质检单号与隔离库位后，我再开隔离单。',
        '请回复质检单号 + 目标库位（如 Q-隔离-03）。',
      ].join('\n'),
      ago({ minutes: 2 }),
    ),
  ],
}

const thWhRma: Thread = {
  id: 'th-wh-rma',
  jobPack: 'warehouse',
  title: '退货 · RMA-220',
  updatedAt: ago({ minutes: 3 }),
  messages: [
    m(
      'm-in-rma-hi',
      'assistant',
      '本会话只追退货 RMA-220。入库 A-17、紧急补料不在这里。事项已超时挂起，群保留继续追。',
      ago({ hours: 6, minutes: 5 }),
    ),
    m(
      'm-in-rma-cap',
      'user',
      '退货 RMA-220 到仓，质检结论和责任方还没齐',
      ago({ hours: 6 }),
    ),
    m(
      'm-in-rma-dx',
      'assistant',
      '问题成立：RMA-220 责任归属未对齐。已有协同群「退货 RMA-220 · AI推动」，超时后挂起不散群。',
      ago({ hours: 5, minutes: 50 }),
      {
        collabSuggest: {
          matterId: 'tk-wh-04',
          matterTitle: '退货 RMA-220 · AI推动',
          diagnosis: '定责失败 · 超 SLA。群保留继续追，步骤仍可催办/补材料。',
          question: '@赵质检 责任方与质检结论何时齐？',
          stakeholderIds: ['c-zhao', 'c-chen'],
          preferredKind: 'group',
          actionMode: 'return',
          returnConvId: 'im-g-rma-timeout',
          groupTitle: '退货 RMA-220 · AI推动',
          ctaLabel: '回到退货协同',
          assistantThreadId: 'th-wh-rma',
          originCaptureMsgId: 'm-in-rma-cap',
          originAssistantMsgId: 'm-in-rma-dx',
          originLocator:
            '助理「退货 · RMA-220」入诊 #m-in-rma-cap · 诊断 #m-in-rma-dx · 数据源 退货单 RMA-220 · 工作记录 tk-wh-04 · 协同群「退货 RMA-220 · AI推动」#im-g-rma-timeout',
        },
      },
    ),
    m(
      'm-in-8',
      'assistant',
      [
        '【协同进度同步 · 自动 · 超时异常】',
        '定位：助理「退货 · RMA-220」入诊 #m-in-rma-cap · 诊断 #m-in-rma-dx · 工作记录 tk-wh-04 · 协同群「退货 RMA-220 · AI推动」#im-g-rma-timeout',
        '事项：退货 RMA-220 · AI推动',
        '问题：质检责任归属未对齐 · 超 SLA',
        '结局：行政异常 · 群保留继续追',
        '',
        '（AI 已感知协同进度 · 事项「退货 RMA-220 · AI推动」）',
        '可点「沟通」进入「退货 RMA-220 · AI推动」群继续推动；或带核心信息回问我。',
      ].join('\n'),
      ago({ minutes: 3 }),
    ),
  ],
}

const thWhBin: Thread = {
  id: 'th-wh-bin',
  jobPack: 'warehouse',
  title: '容器 · 回收冷静期',
  updatedAt: ago({ minutes: 50 }),
  messages: [
    m(
      'm-in-bin-hi',
      'assistant',
      '本会话只办容器回收过账。入库审批不在这里。事项已回写，群在解散冷静期。',
      ago({ hours: 3, minutes: 5 }),
    ),
    m(
      'm-in-bin-cap',
      'user',
      '空托盘回收 28 托，帮我过账',
      ago({ hours: 3 }),
    ),
    m(
      'm-in-bin-dx',
      'assistant',
      '容器账已对齐。事项已办结，协同群「容器回收 · 冷静期」进入解散冷静期。',
      ago({ hours: 2, minutes: 10 }),
      {
        collabSuggest: {
          matterId: 'tk-wh-06',
          matterTitle: '容器回收 · 冷静期',
          diagnosis: '回收 28 托已回写 · 冷静期未散。',
          question: '冷静期内有交流将重计解散。',
          stakeholderIds: ['c-chen', 'c-liu'],
          preferredKind: 'group',
          actionMode: 'return',
          returnConvId: 'im-g-bin-cool',
          groupTitle: '容器回收 · 冷静期',
          ctaLabel: '回到容器协同',
          assistantThreadId: 'th-wh-bin',
          originCaptureMsgId: 'm-in-bin-cap',
          originAssistantMsgId: 'm-in-bin-dx',
          originLocator:
            '助理「容器 · 回收冷静期」入诊 #m-in-bin-cap · 诊断 #m-in-bin-dx · 数据源 容器回收过账 BIN-022 · 工作记录 tk-wh-06 · 协同群「容器回收 · 冷静期」#im-g-bin-cool',
        },
      },
    ),
    syncProgress(
      'm-in-bin-sync',
      '容器回收 · 冷静期',
      '助理「容器 · 回收冷静期」入诊 #m-in-bin-cap · 诊断 #m-in-bin-dx · 数据源 容器回收过账 BIN-022 · 工作记录 tk-wh-06 · 协同群「容器回收 · 冷静期」#im-g-bin-cool',
      '已回写 28 托 · 群进入解散冷静期',
      ago({ minutes: 50 }),
    ),
  ],
}

const thWhOutbound: Thread = {
  id: 'th-wh-outbound',
  jobPack: 'warehouse',
  title: '出库 · SO-8841 已结案',
  updatedAt: ago({ hours: 2 }),
  messages: [
    m('m-out-0', 'user', '办理出库 SO-8841', ago({ hours: 2, minutes: 15 })),
    m(
      'm-out-dx',
      'assistant',
      '拣货差异 1 件，需人对齐后过账。已有协同群「出库 SO-8841 · 已结案」。',
      ago({ hours: 2, minutes: 10 }),
      {
        collabSuggest: {
          matterId: 'tk-wh-02',
          matterTitle: '出库 SO-8841 · 已结案',
          diagnosis: '出库复核争议：拣货差异 1 件。AI 不能代签过账。',
          question: '@刘仓管 差异是否串位？@陈主管 可否过账？',
          stakeholderIds: ['c-liu', 'c-chen'],
          preferredKind: 'group',
          actionMode: 'return',
          returnConvId: 'im-g-out-done',
          groupTitle: '出库 SO-8841 · 已结案',
          ctaLabel: '看出库结案',
          assistantThreadId: 'th-wh-outbound',
          originCaptureMsgId: 'm-out-0',
          originAssistantMsgId: 'm-out-dx',
          originLocator:
            '助理「出库 · SO-8841 已结案」入诊 #m-out-0 · 诊断 #m-out-dx · 数据源 出库指令 SO-8841 · 工作记录 tk-wh-02 · 协同群「出库 SO-8841 · 已结案」#im-g-out-done',
        },
      },
    ),
    m(
      'm-out-1',
      'assistant',
      `已完成出库过账。\n账本：OUT-${dayTag()}-008 · SO-8841`,
      ago({ hours: 2 }),
    ),
    m(
      'm-out-2',
      'assistant',
      [
        '【协同进度同步 · 自动 · 办结】',
        '定位：助理「出库 · SO-8841 已结案」入诊 #m-out-0 · 诊断 #m-out-dx · 工作记录 tk-wh-02 · 协同群「出库 SO-8841 · 已结案」#im-g-out-done',
        '事项：出库 SO-8841 · 已结案',
        '结论：差异关闭 · 已过账 · 准时结案记优秀',
        '结局：正常办结 · 普通行程 · 群已解散（事结群散）',
        '',
        '（AI 已感知协同进度 · 事项「出库 SO-8841 · 已结案」）',
      ].join('\n'),
      ago({ hours: 1, minutes: 50 }),
    ),
  ],
}

const thWhCount: Thread = {
  id: 'th-wh-count',
  jobPack: 'warehouse',
  title: '盘点 · B 区进行中',
  updatedAt: ago({ minutes: 25 }),
  messages: [
    m('m-ct-0', 'user', '开始库位盘点 B 区', ago({ minutes: 28 })),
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
      'm-bd-hi',
      'assistant',
      '本会话只推二号线这块看板。四号线起已在协同群的对照，请打开「线体对照 · 已在群内」。',
      ago({ hours: 1, minutes: 8 }),
    ),
    m(
      'm-bd-0',
      'user',
      '识别到产线看板：二号线 · 计划 200 · 完成 148 · 异常 2',
      ago({ hours: 1, minutes: 6 }),
      { modality: 'image', imageSource: 'camera', imageUrl: mockImageDataUrl('board') },
    ),
    m(
      'm-bd-1',
      'assistant',
      '已解析 MES 看板。\n· 对应「二号线异常 · AI推动」\n· 缺料停线，AI 无法代确认 SKU/数量与能否调拨。\n\n仓储入库单、财务报销本包不可见。',
      ago({ hours: 1, minutes: 5 }),
    ),
    m('m-bd-2', 'user', '这单异常怎么推？', ago({ hours: 1, minutes: 2 })),
    m(
      'm-bd-3',
      'assistant',
      '问题成立：线体 3 缺料停线。AI 不能代认领、代调拨、代现场确认。问不平：建议锁事锁人，由你接受后我再主持异常协同。',
      ago({ hours: 1 }),
      {
        collabSuggest: {
          matterId: 'tk-ws-02',
          matterTitle: '二号线异常 · AI推动',
          diagnosis:
            '看板入诊：二号线异常 2 · 事项「二号线异常 · AI推动」缺料停线。AI 不能代确认规格与调拨。尚未建群。',
          question: '@王班长 缺料 SKU 与数量？@张仓管 线边是否可调拨？',
          stakeholderIds: ['c-wang', 'c-zhang'],
          preferredKind: 'group',
          scene: 'andon',
          actionMode: 'create',
          groupTitle: '二号线异常 · AI推动',
          ctaLabel: '接受建议并建群',
          assistantThreadId: 'th-ws-board',
          originCaptureMsgId: 'm-bd-0',
          originAssistantMsgId: 'm-bd-3',
          originLocator:
            '助理「看板 · 二号线异常」入诊 #m-bd-0 · 诊断 #m-bd-3 · 数据源 MES 看板拍照 · 工作记录 tk-ws-02 · 待当事人接受建议后建群',
        },
      },
    ),
  ],
}

const thWsAndon: Thread = {
  id: 'th-ws-andon',
  jobPack: 'workshop',
  title: '线体对照 · 已在群内',
  updatedAt: ago({ minutes: 3 }),
  messages: [
    m(
      'm-bd-andon-hi',
      'assistant',
      '本会话只对照已建群的线体异常与质检结案。二号线尚未建群，请回到「看板 · 二号线异常」。',
      ago({ hours: 5, minutes: 10 }),
    ),
    m(
      'm-bd-l4-cap',
      'user',
      '识别到四号线报障：传感器 E-19 · 停机闪红',
      ago({ minutes: 40 }),
      { modality: 'image', imageSource: 'camera', imageUrl: mockImageDataUrl('board') },
    ),
    m(
      'm-bd-l4-dx',
      'assistant',
      '问题成立：线体 4 疑似误报。已有协同群「四号线异常 · AI推动」。王班长已认领，待现场确认。',
      ago({ minutes: 38 }),
      {
        collabSuggest: {
          matterId: 'tk-ws-07',
          matterTitle: '四号线异常 · AI推动',
          diagnosis: 'E-19 传感器误报待现场确认。情况属实可不传附件；确认异常须图或视频。',
          question: '@王班长 现场确认属实还是异常？',
          stakeholderIds: ['c-wang', 'c-xu'],
          preferredKind: 'group',
          scene: 'andon',
          actionMode: 'return',
          returnConvId: 'im-g-line4',
          groupTitle: '四号线异常 · AI推动',
          ctaLabel: '去现场确认',
          assistantThreadId: 'th-ws-andon',
          originCaptureMsgId: 'm-bd-l4-cap',
          originAssistantMsgId: 'm-bd-l4-dx',
          originLocator:
            '助理「线体对照 · 已在群内」入诊 #m-bd-l4-cap · 诊断 #m-bd-l4-dx · 数据源 四号线现场报障 E-19 · 工作记录 tk-ws-07 · 协同群「四号线异常 · AI推动」#im-g-line4',
        },
      },
    ),
    syncProgress(
      'm-bd-l4-sync',
      '四号线异常 · AI推动',
      '助理「线体对照 · 已在群内」入诊 #m-bd-l4-cap · 诊断 #m-bd-l4-dx · 数据源 四号线现场报障 E-19 · 工作记录 tk-ws-07 · 协同群「四号线异常 · AI推动」#im-g-line4',
      '王班长已认领 · 待现场确认',
      ago({ minutes: 25 }),
    ),
    m(
      'm-bd-l5-cap',
      'user',
      '五号线缺热缩膜，包材不够包',
      ago({ minutes: 12 }),
      { modality: 'image', imageSource: 'camera', imageUrl: mockImageDataUrl('board') },
    ),
    m(
      'm-bd-l5-dx',
      'assistant',
      '五号线缺包材：王班长已认领并指定刘仓管接应，对方未确认前责任不转移。协同群「五号线异常 · AI推动」。',
      ago({ minutes: 4 }),
      {
        collabSuggest: {
          matterId: 'tk-ws-08',
          matterTitle: '五号线异常 · AI推动',
          diagnosis: '转派待接应。仓管岗（刘仓管）可接受或拒绝。',
          question: '@刘仓管 能否接应调拨？',
          stakeholderIds: ['c-liu', 'c-wang'],
          preferredKind: 'group',
          scene: 'andon',
          actionMode: 'return',
          returnConvId: 'im-g-line5',
          groupTitle: '五号线异常 · AI推动',
          ctaLabel: '去转派接应',
          assistantThreadId: 'th-ws-andon',
          originCaptureMsgId: 'm-bd-l5-cap',
          originAssistantMsgId: 'm-bd-l5-dx',
          originLocator:
            '助理「线体对照 · 已在群内」入诊 #m-bd-l5-cap · 诊断 #m-bd-l5-dx · 数据源 五号线缺热缩膜现场报障 · 工作记录 tk-ws-08 · 协同群「五号线异常 · AI推动」#im-g-line5',
        },
      },
    ),
    syncProgress(
      'm-bd-l5-sync',
      '五号线异常 · AI推动',
      '助理「线体对照 · 已在群内」入诊 #m-bd-l5-cap · 诊断 #m-bd-l5-dx · 数据源 五号线缺热缩膜现场报障 · 工作记录 tk-ws-08 · 协同群「五号线异常 · AI推动」#im-g-line5',
      '已拉刘仓管进群 · 转派待接受 · 责任未转移',
      ago({ minutes: 3 }),
    ),
    m(
      'm-bd-l6-cap',
      'user',
      '六号线液压泄漏，还没人认领',
      ago({ minutes: 2.5 }),
      { modality: 'voice', voiceSec: 3.1 },
    ),
    m(
      'm-bd-l6-dx',
      'assistant',
      '未认领已超时升级。协同群「六号线异常 · AI推动」挂警告，认领/转派/现场确认仍可操作。',
      ago({ minutes: 2.2 }),
      {
        collabSuggest: {
          matterId: 'tk-ws-09',
          matterTitle: '六号线异常 · AI推动',
          diagnosis: '液压泄漏未认领超时 · 已 @陈主管。',
          question: '@何班长 是否认领？超时不锁流程。',
          stakeholderIds: ['c-he', 'c-chen'],
          preferredKind: 'group',
          scene: 'andon',
          actionMode: 'return',
          returnConvId: 'im-g-line6',
          groupTitle: '六号线异常 · AI推动',
          ctaLabel: '去超时异常群',
          assistantThreadId: 'th-ws-andon',
          originCaptureMsgId: 'm-bd-l6-cap',
          originAssistantMsgId: 'm-bd-l6-dx',
          originLocator:
            '助理「线体对照 · 已在群内」入诊 #m-bd-l6-cap · 诊断 #m-bd-l6-dx · 数据源 六号线液压泄漏未认领 · 工作记录 tk-ws-09 · 协同群「六号线异常 · AI推动」#im-g-line6',
        },
      },
    ),
    syncProgress(
      'm-bd-l6-sync',
      '六号线异常 · AI推动',
      '助理「线体对照 · 已在群内」入诊 #m-bd-l6-cap · 诊断 #m-bd-l6-dx · 数据源 六号线液压泄漏未认领 · 工作记录 tk-ws-09 · 协同群「六号线异常 · AI推动」#im-g-line6',
      '未认领超时升级 · 警告挂起 · 步骤可续',
      ago({ minutes: 2 }),
    ),
    m(
      'm-bd-l7-cap',
      'user',
      '七号线转派刘仓管一直没接',
      ago({ minutes: 1.8 }),
    ),
    m(
      'm-bd-l7-dx',
      'assistant',
      '转派已作废：刘仓管超时未接记个人异常；主卡恢复转派。可补超时理由。协同群「七号线异常 · AI推动」。',
      ago({ minutes: 1.5 }),
      {
        collabSuggest: {
          matterId: 'tk-ws-10',
          matterTitle: '七号线异常 · AI推动',
          diagnosis: '接应卡作废 · 责任仍在王班长 · 可再转派或现场确认。',
          question: '@王班长 重新指定接应人或现场确认？',
          stakeholderIds: ['c-wang', 'c-liu'],
          preferredKind: 'group',
          scene: 'andon',
          actionMode: 'return',
          returnConvId: 'im-g-line7',
          groupTitle: '七号线异常 · AI推动',
          ctaLabel: '去转派作废群',
          assistantThreadId: 'th-ws-andon',
          originCaptureMsgId: 'm-bd-l7-cap',
          originAssistantMsgId: 'm-bd-l7-dx',
          originLocator:
            '助理「线体对照 · 已在群内」入诊 #m-bd-l7-cap · 诊断 #m-bd-l7-dx · 数据源 七号线转派超时作废 · 工作记录 tk-ws-10 · 协同群「七号线异常 · AI推动」#im-g-line7',
        },
      },
    ),
    syncProgress(
      'm-bd-l7-sync',
      '七号线异常 · AI推动',
      '助理「线体对照 · 已在群内」入诊 #m-bd-l7-cap · 诊断 #m-bd-l7-dx · 数据源 七号线转派超时作废 · 工作记录 tk-ws-10 · 协同群「七号线异常 · AI推动」#im-g-line7',
      '接应卡已作废 · 刘仓管个人超时异常 · 主卡可再转派',
      ago({ minutes: 1.2 }),
    ),
    m(
      'm-bd-qc-cap',
      'user',
      '质检批次 Q-88 结果出来了',
      ago({ minutes: 1 }),
    ),
    m(
      'm-bd-qc-dx',
      'assistant',
      '判定合格已回写工单。协同群「质检 Q-88 · 已结案」已由行政确认后立即解散。',
      ago({ minutes: 0.8 }),
      {
        collabSuggest: {
          matterId: 'tk-ws-03',
          matterTitle: '质检 Q-88 · 已结案',
          diagnosis: '合格回写完成 · 事结群散（人工）。',
          question: '可在事件档案查看办结归因。',
          stakeholderIds: ['c-zhao', 'c-sun'],
          preferredKind: 'group',
          actionMode: 'return',
          returnConvId: 'im-g-qc-manual',
          groupTitle: '质检 Q-88 · 已结案',
          ctaLabel: '看结案档案',
          assistantThreadId: 'th-ws-andon',
          originCaptureMsgId: 'm-bd-qc-cap',
          originAssistantMsgId: 'm-bd-qc-dx',
          originLocator:
            '助理「线体对照 · 已在群内」入诊 #m-bd-qc-cap · 诊断 #m-bd-qc-dx · 数据源 质检录入 Q-88 · 工作记录 tk-ws-03 · 协同群「质检 Q-88 · 已结案」#im-g-qc-manual',
        },
      },
    ),
    syncProgress(
      'm-bd-qc-sync',
      '质检 Q-88 · 已结案',
      '助理「线体对照 · 已在群内」入诊 #m-bd-qc-cap · 诊断 #m-bd-qc-dx · 数据源 质检录入 Q-88 · 工作记录 tk-ws-03 · 协同群「质检 Q-88 · 已结案」#im-g-qc-manual',
      '合格已回写 · 行政人工解散 · 事结群散',
      ago({ minutes: 0.5 }),
    ),
  ],
}

const thWsReport: Thread = {
  id: 'th-ws-report',
  jobPack: 'workshop',
  title: '报工 · WO-5521',
  updatedAt: ago({ minutes: 30 }),
  messages: [
    m('m-rp-0', 'user', '按工单报工 WO-5521', ago({ minutes: 32 })),
    m(
      'm-rp-1',
      'assistant',
      '已开报工引导。待确认良品数与班次（waiting_user）。',
      ago({ minutes: 30 }),
    ),
  ],
}

/** S4 · 批次直查直追（路径 A 查结不建群 + 路径 B 领料断链追责） */
const thWhTrace: Thread = {
  id: 'th-wh-trace',
  jobPack: 'warehouse',
  title: '批次 · 直查直追',
  updatedAt: ago({ minutes: 8 }),
  messages: [
    m(
      'm-tr-hi',
      'assistant',
      '张仓管，本会话两条路：上面批次链通我在助理里查结、不建群；下面 MES 领料与 WMS 在库对不上，才建议追责。不要和完成率对质、A-17 审批混着看。',
      ago({ minutes: 58 }),
    ),
    m(
      'm-tr-a-cap',
      'user',
      '扫了箱标 L-8821，这批现在在哪？能不能动？',
      ago({ minutes: 55 }),
      { modality: 'image', imageSource: 'camera', imageUrl: mockImageDataUrl('goods') },
    ),
    m(
      'm-tr-a-dx',
      'assistant',
      [
        '【查结 · 不建群】',
        '批次：L-8821',
        '经手：已收货 → 已质检合格 → 已入库',
        '当前态：库位 Q-良品-12 · 责任岗仓储',
        '判定：事实链闭合 · 可按良品库存规则流转',
        '工作记录：在库直查 · 批次 L-8821 · 已办结',
        '协同：不拉群',
      ].join('\n'),
      ago({ minutes: 52 }),
    ),
    m(
      'm-tr-b-cap',
      'user',
      '王班长说工单上 M-4410 已经领料上线了，我这边 WMS 还显示在库。到底谁的账？',
      ago({ minutes: 50 }),
    ),
    m(
      'm-tr-b-dx',
      'assistant',
      '诊断：账实断链。MES 扣料与 WMS 在库不能同时成立，AI 不能改出库账，也不能替人定责。问不了平：建议锁事锁人，由你决定要不要接受建议追责；接受后我再主持催双方举证。',
      ago({ minutes: 48 }),
      {
        collabSuggest: {
          matterId: 'tk-wh-s4-b',
          /** 三名同词：工作记录 / 事件 / 群 = 领料断链追责 · AI推动 */
          matterTitle: '领料断链追责 · AI推动',
          diagnosis:
            '批次 M-4410：车间称 MES 已领料上线，仓储称 WMS 仍在库未出。AI 不能改库存账、不能定责。尚未建群。',
          question: '@王班长 领料/扣料凭证与工单节点？@张仓管 出库单与库位账是否同一窗口？',
          stakeholderIds: ['c-wang', 'c-zhang'],
          preferredKind: 'group',
          crossDomainWarn: true,
          scene: 'trace',
          actionMode: 'create',
          groupTitle: '领料断链追责 · AI推动',
          ctaLabel: '接受建议并追责',
          assistantThreadId: 'th-wh-trace',
          originCaptureMsgId: 'm-tr-b-cap',
          originAssistantMsgId: 'm-tr-b-dx',
          originLocator:
            '助理「批次 · 直查直追」入诊 #m-tr-b-cap · 诊断 #m-tr-b-dx · 数据源 MES 领料 + WMS 库位 · 工作记录 tk-wh-s4-b「领料断链追责 · AI推动」· 待当事人接受建议后建群',
          sides: [
            { label: '车间主张 · ', claim: 'MES 已扣料 · 工单显示已领料上线' },
            { label: '仓储主张 · ', claim: 'WMS 库位仍有账 · 未见出库过账' },
          ],
        },
      },
    ),
  ],
}

/** S3 · 仓储完成率对账（路径 A 助理内结 + 路径 B 对质群） */
const thWhRate: Thread = {
  id: 'th-wh-rate',
  jobPack: 'warehouse',
  title: '完成率 · 日报对账',
  updatedAt: ago({ minutes: 9 }),
  messages: [
    m(
      'm-rt-hi',
      'assistant',
      '张仓管，本会话两条路不要混：上面那条能用在途算平，我在助理里结、不建群；下面质检和账面各执一词，才建议对质。',
      ago({ minutes: 65 }),
    ),
    m(
      'm-rt-a-cap',
      'user',
      '早报完成率 96%，WMS 入库折算只有 88%，是不是数虚了？',
      ago({ minutes: 62 }),
      { modality: 'image', imageSource: 'album', imageUrl: mockImageDataUrl('receipt') },
    ),
    m(
      'm-rt-a-dx',
      'assistant',
      [
        '【对账内结 · 不建群】',
        '缺口：成立（日报 96% · WMS 折算 88%）',
        '解释：日报窗口含在途 8 托（未过账）',
        '折算：纳入后 = 96%，与日报一致',
        '判定：口径差 · 非瞒报',
        '工作记录：完成率口径复核 · 在途托盘 · 已办结',
        '协同：不拉群',
      ].join('\n'),
      ago({ minutes: 58 }),
    ),
    m(
      'm-rt-b-cap',
      'user',
      '赵质检说同一窗口抽检不合格偏高，仓管账面却显示已入完。这个 8 个点解释不了。',
      ago({ minutes: 55 }),
    ),
    m(
      'm-rt-b-dx',
      'assistant',
      '诊断：缺口仍在。抽检结论与过账窗口是否同一批，AI 不能代判，也不能替行政决定考核。问不了平：建议锁事锁人，由你决定要不要接受建议建群；接受后我再主持对质。',
      ago({ minutes: 54 }),
      {
        collabSuggest: {
          matterId: 'tk-wh-s3-b',
          matterTitle: '完成率对质 · AI推动',
          diagnosis:
            '完成率缺口无法用在途托盘解释。赵质检抽检不合格偏高，张仓管账面已入完。AI 不能改抽检结论或入库账，也不能代考核拍板。尚未建群。',
          question: '@赵质检 抽检批次与不良判定依据？@张仓管 过账单据与库位是否同一统计窗口？',
          stakeholderIds: ['c-zhao', 'c-zhang'],
          preferredKind: 'group',
          crossDomainWarn: true,
          scene: 'challenge',
          actionMode: 'create',
          groupTitle: '完成率对质 · AI推动',
          ctaLabel: '接受建议并对质',
          assistantThreadId: 'th-wh-rate',
          originCaptureMsgId: 'm-rt-b-cap',
          originAssistantMsgId: 'm-rt-b-dx',
          originLocator:
            '助理「完成率 · 日报对账」入诊 #m-rt-b-cap · 诊断 #m-rt-b-dx · 数据源 日报完成率表 + 质检抽检摘要 · 工作记录 tk-wh-s3-b · 待当事人接受建议后建群',
          sides: [
            { label: '质检主张 · ', claim: '同一窗口抽检不合格偏高' },
            { label: '仓管主张 · ', claim: '账面显示已入完' },
          ],
        },
      },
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
      ago({ minutes: 50 }),
    ),
    m('m-fn-1', 'user', '提交差旅报销单', ago({ minutes: 48 })),
    m(
      'm-fn-2',
      'assistant',
      '发票 OCR 通过 · **待钱经理审批**（超 3 千规则）。AI 不能代签。问不平：建议锁事锁人，由你接受后我再主持催办。',
      ago({ minutes: 45 }),
      {
        collabSuggest: {
          matterId: 'tk-fin-02',
          matterTitle: '员工报销 · 差旅 9 月',
          diagnosis: '超 3 千须经理审批。AI 不能代签。尚未建群。',
          question: '审批人何时过签？',
          stakeholderIds: ['c-du'],
          preferredKind: 'group',
          actionMode: 'create',
          groupTitle: '差旅报销 · AI推动',
          ctaLabel: '接受建议并建群',
          assistantThreadId: 'th-fin-expense',
          originCaptureMsgId: 'm-fn-1',
          originAssistantMsgId: 'm-fn-2',
          originLocator:
            '助理「报销 · 差旅待批」入诊 #m-fn-1 · 诊断 #m-fn-2 · 数据源 差旅报销单 OCR · 工作记录 tk-fin-02 · 待当事人接受建议后建群',
        },
      },
    ),
  ],
}

const thFinBank: Thread = {
  id: 'th-fin-bank',
  jobPack: 'finance',
  title: '对账 · 基本户',
  updatedAt: ago({ minutes: 22 }),
  messages: [
    m('m-fb-0', 'user', '完成银行对账基本户', ago({ minutes: 25 })),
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
    m('m-oa-0', 'user', '提交年假 2 天', ago({ minutes: 15 })),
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
    m('m-ov-0', 'user', '访客接待验厂团 6 人', ago({ minutes: 28 })),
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
    m('m-gn-0', 'user', '整理今天评审会议纪要', ago({ hours: 3, minutes: 5 })),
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
    m('m-gm-0', 'user', '安排明天下午评审会议', ago({ minutes: 58 })),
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
  thWhRma,
  thWhBin,
  thWhOutbound,
  thWhCount,
  thWhRate,
  thWhTrace,
  thWsBoard,
  thWsAndon,
  thWsReport,
  thFinExpense,
  thFinBank,
  thOaLeave,
  thOaVisit,
  thGenNote,
  thGenMeet,
]

enforceThreadMessageTimeMono(SEED_THREADS)

/** 各岗位包默认打开的会话 */
export const DEFAULT_THREAD_BY_JOB: Record<JobPack, string> = {
  warehouse: 'th-wh-inbound',
  workshop: 'th-ws-board',
  finance: 'th-fin-expense',
  admin_oa: 'th-oa-leave',
  general: 'th-gen-note',
}
