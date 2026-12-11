/**
 * Buddy v2 IM 种子 — 全流程闭环 Mock（逼近真实使用链）
 *
 * 会话三分法：
 * A · AI 推动群：助理发起 · AI 主持 · 按进度贴标签（A-17 / 二号线 / RMA / SO结案）
 * B · 普通沟通群：人主动建群（仓储中心日常）
 * C · 私人一对一：主动找人（赵质检闲聊，无事项条）
 */
import { ago, atToday } from '../demo-time'
import { mockImageDataUrl } from '../demo-media'
import type {
  ArchiveRecord,
  ImContact,
  ImConversation,
  ImDissolvePolicy,
  ImMessage,
  JourneyRecord,
  SlaPolicy,
  ImAndonPolicy,
} from './types'
import { pinOrigin } from './types'
import {
  EXTRA_ARCHIVES,
  EXTRA_CONVERSATIONS,
  EXTRA_JOURNEYS,
} from './seed-scenes'

export const BUDDY_AI_ID = 'buddy-ai'

/** 组织架构 Mock · 多部门多人（通讯录 / 建群选人） */
export const SEED_CONTACTS: ImContact[] = [
  // 仓储中心
  { id: 'c-zhang', name: '张仓管', dept: '仓储中心', title: '仓管员', jobPack: 'warehouse' },
  { id: 'c-chen', name: '陈主管', dept: '仓储中心', title: '仓管主管', jobPack: 'warehouse' },
  { id: 'c-liu', name: '刘仓管', dept: '仓储中心', title: '仓管员', jobPack: 'warehouse' },
  { id: 'c-wu', name: '吴仓管', dept: '仓储中心', title: '仓管员', jobPack: 'warehouse' },
  { id: 'c-ma', name: '马仓管', dept: '仓储中心', title: '仓管员', jobPack: 'warehouse' },
  { id: 'c-guo', name: '郭库管', dept: '仓储中心', title: '库位专员', jobPack: 'warehouse' },
  // 一车间
  { id: 'c-wang', name: '王班长', dept: '一车间', title: '班长', jobPack: 'workshop' },
  { id: 'c-zhao', name: '赵质检', dept: '一车间', title: '质检员', jobPack: 'workshop' },
  { id: 'c-zhou', name: '周操作', dept: '一车间', title: '操作工', jobPack: 'workshop' },
  { id: 'c-xu', name: '徐维修', dept: '一车间', title: '设备员', jobPack: 'workshop' },
  // 二车间
  { id: 'c-he', name: '何班长', dept: '二车间', title: '班长', jobPack: 'workshop' },
  { id: 'c-feng', name: '冯质检', dept: '二车间', title: '质检员', jobPack: 'workshop' },
  { id: 'c-yuan', name: '袁操作', dept: '二车间', title: '操作工', jobPack: 'workshop' },
  { id: 'c-han', name: '韩维修', dept: '二车间', title: '设备员', jobPack: 'workshop' },
  // 物流部
  { id: 'c-shi', name: '石物流', dept: '物流部', title: '调度员', jobPack: 'warehouse' },
  { id: 'c-lu', name: '陆司机', dept: '物流部', title: '司机', jobPack: 'warehouse' },
  { id: 'c-bei', name: '贝调度', dept: '物流部', title: '调度主管', jobPack: 'warehouse' },
  // 财务部
  { id: 'c-li', name: '李财务', dept: '财务部', title: '会计', jobPack: 'finance' },
  { id: 'c-qin', name: '秦出纳', dept: '财务部', title: '出纳', jobPack: 'finance' },
  { id: 'c-du', name: '杜会计', dept: '财务部', title: '成本会计', jobPack: 'finance' },
  // 行政部
  { id: 'c-sun', name: '孙行政', dept: '行政部', title: '行政专员', jobPack: 'admin_oa' },
  { id: 'c-cai', name: '蔡人事', dept: '行政部', title: '人事专员', jobPack: 'admin_oa' },
  { id: 'c-jiang', name: '蒋行政', dept: '行政部', title: '行政助理', jobPack: 'admin_oa' },
  // 采购 / 品质 / 总经办
  { id: 'c-pan', name: '潘采购', dept: '采购部', title: '采购员', jobPack: 'general' },
  { id: 'c-tang', name: '唐采购', dept: '采购部', title: '采购主管', jobPack: 'general' },
  { id: 'c-qi', name: '齐品质', dept: '品质部', title: '品质工程师', jobPack: 'workshop' },
  { id: 'c-wei', name: '魏品质', dept: '品质部', title: '来料检验', jobPack: 'workshop' },
  { id: 'c-exec', name: '周总', dept: '总经办', title: '总经理', jobPack: 'general' },
  { id: 'c-deng', name: '邓助总', dept: '总经办', title: '助理总经理', jobPack: 'general' },
]

/** 部门展示顺序（通讯录树） */
export const ORG_DEPT_ORDER = [
  '仓储中心',
  '一车间',
  '二车间',
  '物流部',
  '品质部',
  '采购部',
  '财务部',
  '行政部',
  '总经办',
] as const

function msg(
  id: string,
  convId: string,
  fromId: string,
  text: string,
  at: number,
  extra?: Partial<ImMessage>,
): ImMessage {
  return { id, convId, kind: 'text', fromId, text, at, ...extra }
}

function originOpen(locator: string, body: string) {
  return `【AI 诊断开场 · 主持】\n入诊定位：${locator}\n${body}`
}

/** —— C. 私人一对一（无事项 · 无 AI 主持）—— */
const dmZhaoPersonal: ImConversation = {
  id: 'im-dm-zhao',
  kind: 'dm',
  category: 'dm',
  title: '赵质检',
  memberIds: ['c-zhang', 'c-zhao'],
  members: [
    { contactId: 'c-zhang', role: 'member' },
    { contactId: 'c-zhao', role: 'member' },
  ],
  updatedAt: atToday(9, 40),
  unread: 0,
  jobPack: 'warehouse',
  previewHint: '中午一起去食堂？',
  messages: [
    msg('zp-0', 'im-dm-zhao', 'c-zhang', '赵工，今天下午盘点 B 区你还去吗？', atToday(9, 30)),
    msg('zp-1', 'im-dm-zhao', 'c-zhao', '去，十点半左右到。', atToday(9, 35)),
    msg('zp-2', 'im-dm-zhao', 'c-zhang', '中午一起去食堂？', atToday(9, 40)),
  ],
}

/** —— B. 普通沟通群（人主动 · 无事项 lifecycle）—— */
const groupWarehouseCasual: ImConversation = {
  id: 'im-g-wh-daily',
  kind: 'group',
  category: 'normal_group',
  title: '仓储中心日常',
  memberIds: ['c-zhang', 'c-chen', 'c-liu'],
  members: [
    { contactId: 'c-chen', role: 'owner' },
    { contactId: 'c-zhang', role: 'member' },
    { contactId: 'c-liu', role: 'member' },
  ],
  updatedAt: atToday(8, 55),
  unread: 0,
  jobPack: 'warehouse',
  previewHint: '下午叉车维保，注意绕行。',
  messages: [
    msg('wd-0', 'im-g-wh-daily', 'c-chen', '各位，本周安全巡检表记得交。', atToday(8, 20)),
    msg('wd-1', 'im-g-wh-daily', 'c-liu', '收到。', atToday(8, 25)),
    msg('wd-2', 'im-g-wh-daily', 'c-chen', '下午叉车维保，注意绕行。', atToday(8, 55)),
  ],
}

/** —— A3. 出库结案 AI 推动群（已办结 · 已散群）—— */
const groupOutboundDone: ImConversation = {
  id: 'im-g-out-done',
  kind: 'group',
  category: 'ai_push',
  title: '出库 SO-8841 · 已结案',
  memberIds: [BUDDY_AI_ID, 'c-zhang', 'c-chen', 'c-liu', 'c-sun'],
  members: [
    { contactId: BUDDY_AI_ID, role: 'owner', nickname: '主持' },
    { contactId: 'c-zhang', role: 'member' },
    { contactId: 'c-chen', role: 'admin' },
    { contactId: 'c-liu', role: 'member' },
    { contactId: 'c-sun', role: 'member', nickname: '行政存档' },
  ],
  updatedAt: atToday(8, 40),
  unread: 0,
  matterId: 'tk-wh-02',
  matterTitle: '出库 SO-8841 · 已结案',
  jobPack: 'warehouse',
  assistantThreadId: 'th-wh-outbound',
  originFromAssistant: true,
  ...pinOrigin({
    threadTitle: '出库 · SO-8841 已结案',
    captureMsgId: 'm-out-0',
    diagnoseMsgId: 'm-out-dx',
    source: '出库指令 SO-8841',
    matterId: 'tk-wh-02',
    convId: 'im-g-out-done',
  }),
  lifecycle: 'closed',
  dissolved: true,
  previewHint: '已办结解散 · 见行程记录',
  lastSyncBrief:
    '定位：助理「出库 · SO-8841 已结案」入诊 #m-out-0 · 诊断 #m-out-dx · 工作记录 tk-wh-02\n【同步·办结】SO-8841 复核差异已关闭并过账；行政收档记优秀；场景群已自动解散。',
  lastSyncAt: atToday(8, 42),
  messages: [
    msg(
      'od-0',
      'im-g-out-done',
      BUDDY_AI_ID,
      originOpen(
        '助理「出库 · SO-8841 已结案」入诊 #m-out-0 · 诊断 #m-out-dx · 数据源 出库指令 SO-8841 · 工作记录 tk-wh-02 · 协同群「出库 SO-8841 · 已结案」#im-g-out-done',
        '出库复核争议：拣货差异 1 件。需人对齐后过账。',
      ),
      atToday(7, 10),
      {
        kind: 'ai_open',
        matterId: 'tk-wh-02',
        matterTitle: '出库 SO-8841 · 已结案',
        mentionIds: ['c-liu', 'c-chen'],
      },
    ),
    msg('od-1', 'im-g-out-done', 'c-liu', '复核拍照', atToday(7, 25), {
      kind: 'image',
      imageUrl: mockImageDataUrl('goods'),
      text: '货位复核 · SO-8841',
    }),
    msg('od-2', 'im-g-out-done', 'c-liu', '差异已找回，是串位。出库单附件发群。', atToday(7, 40)),
    msg('od-3', 'im-g-out-done', 'c-liu', 'SO-8841-复核说明.docx', atToday(7, 42), {
      kind: 'file',
      fileName: 'SO-8841-复核说明.docx',
      fileSize: '86 KB',
      fileExt: 'DOCX',
    }),
    msg('od-4', 'im-g-out-done', 'c-chen', '确认，可以过账。', atToday(8, 5)),
    msg('od-5', 'im-g-out-done', BUDDY_AI_ID, '【结论回写】差异关闭 · 出库已过账 · 任务卡 → 已完成', atToday(8, 15), { kind: 'system' }),
    msg('od-6', 'im-g-out-done', BUDDY_AI_ID, '任务卡片', atToday(8, 15) + 500, {
      kind: 'task_card',
      matterId: 'tk-wh-02',
      matterTitle: '出库 SO-8841 · 已结案',
      matterStatus: '已完成',
      text: 'OUT 单据已生成 · 拣货复核通过',
    }),
    msg('od-7', 'im-g-out-done', BUDDY_AI_ID, '【办结】事项已闭环 · 场景群即将自动解散（事结群散）', atToday(8, 40), { kind: 'system' }),
    msg('od-8', 'im-g-out-done', 'c-sun', '行政已收档，本月准时结案记优秀一次。', atToday(8, 42)),
  ],
}

/** —— A4. 超时挂起 AI 推动群（警告挂起 · 不解散 · 步骤仍可继续）—— */
const groupTimeoutAbnormal: ImConversation = {
  id: 'im-g-rma-timeout',
  kind: 'group',
  category: 'ai_push',
  title: '退货 RMA-220 · AI推动',
  memberIds: [BUDDY_AI_ID, 'c-zhang', 'c-zhao', 'c-chen', 'c-sun'],
  members: [
    { contactId: BUDDY_AI_ID, role: 'owner', nickname: '主持' },
    { contactId: 'c-zhang', role: 'member' },
    { contactId: 'c-zhao', role: 'member', nickname: '质检' },
    { contactId: 'c-chen', role: 'admin' },
    { contactId: 'c-sun', role: 'member', nickname: '行政观察' },
  ],
  updatedAt: ago({ hours: 5 }),
  unread: 2,
  matterId: 'tk-wh-04',
  matterTitle: '退货 RMA-220 · AI推动',
  jobPack: 'warehouse',
  assistantThreadId: 'th-wh-rma',
  originFromAssistant: true,
  ...pinOrigin({
    threadTitle: '退货 · RMA-220',
    captureMsgId: 'm-in-rma-cap',
    diagnoseMsgId: 'm-in-rma-dx',
    source: '退货单 RMA-220 · 责任归属未齐',
    matterId: 'tk-wh-04',
    convId: 'im-g-rma-timeout',
  }),
  lifecycle: 'timeout_abnormal',
  previewHint: '【超时挂起】质检责任归属仍未对齐 · 步骤可续',
  lastSyncBrief:
    '定位：助理「退货 · RMA-220」入诊 #m-in-rma-cap · 诊断 #m-in-rma-dx · 工作记录 tk-wh-04\n【同步·超时挂起】RMA-220 超 SLA · 群挂起不解散 · 催办/补材料/回写仍可操作；已记行政预警。',
  lastSyncAt: ago({ hours: 5 }),
  /** 挂起时进度停留在当前节点，仍可推进后续步骤 */
  timeline: [
    {
      id: 'tl-rma-1',
      kind: 'diagnose',
      label: '诊开场',
      actorName: 'Buddy AI',
      at: ago({ hours: 30 }),
      brief: '锁事锁人 · 定责失败',
    },
    {
      id: 'tl-rma-2',
      kind: 'open_collab',
      label: '建通道',
      actorName: 'Buddy AI',
      at: ago({ hours: 29 }),
      brief: 'AI 推动群已创建',
    },
    {
      id: 'tl-rma-3',
      kind: 'nudge',
      label: '催办',
      actorName: '系统',
      at: ago({ hours: 8 }),
      brief: 'SLA 提醒 + 语音',
    },
    {
      id: 'tl-rma-4',
      kind: 'evidence',
      label: '补材料',
      actorName: '待质检',
      at: ago({ hours: 5 }),
      brief: '挂起中 · 节点可续',
    },
  ],
  messages: [
    msg(
      'rma-0',
      'im-g-rma-timeout',
      BUDDY_AI_ID,
      originOpen(
        '助理「退货 · RMA-220」入诊 #m-in-rma-cap · 诊断 #m-in-rma-dx · 数据源 退货单 RMA-220 · 责任归属未齐 · 工作记录 tk-wh-04 · 协同群「退货 RMA-220 · AI推动」#im-g-rma-timeout',
        '退货入库待补充质检结论与责任归属。AI 无法定责。\n本群由 Buddy AI 主持推动，超时挂起不解散。\n\n核心疑问：@质检 责任方？@陈主管 是否同意暂收？',
      ),
      ago({ hours: 30 }),
      {
        kind: 'ai_open',
        matterId: 'tk-wh-04',
        matterTitle: '退货 RMA-220 · AI推动',
        mentionIds: ['c-zhao', 'c-chen'],
      },
    ),
    msg(
      'rma-task',
      'im-g-rma-timeout',
      BUDDY_AI_ID,
      '请按卡催办、补材料或回写定责结论',
      ago({ hours: 29 }) + 800,
      {
        kind: 'task_card',
        matterId: 'tk-wh-04',
        matterTitle: '退货 RMA-220 · AI推动',
        matterStatus: '超时挂起 · 步骤可续',
        text: '责任归属未齐 · 催办/补材料/回写仍可操作',
      },
    ),
    msg('rma-1', 'im-g-rma-timeout', 'c-zhang', '这单客户催得紧，质检结论能不能今天给？', ago({ hours: 28 })),
    msg('rma-2', 'im-g-rma-timeout', 'c-zhao', '外观有争议，要不要算供应商责任我这边定不了，要工艺一起看。', ago({ hours: 26 })),
    msg('rma-3', 'im-g-rma-timeout', BUDDY_AI_ID, '【自动提醒】节点「提审待补材料」已超 SLA · 站内+语音催办已发', ago({ hours: 8 }), { kind: 'system' }),
    msg(
      'rma-4',
      'im-g-rma-timeout',
      BUDDY_AI_ID,
      '【超时挂起】SLA 预警已记 · 群挂起不解散 · 催办/补材料/回写等步骤仍可继续 · 闭环后再办结（锁事 RMA-220 · 锁人 质检/仓管主管 · 锁问题 责任归属未对齐）',
      ago({ hours: 5 }),
      { kind: 'system' },
    ),
    msg('rma-5', 'im-g-rma-timeout', 'c-sun', '行政已挂异常台账，请本周内闭环，否则计入部门时效考核。', ago({ hours: 4 })),
  ],
}

export const SEED_CONVERSATIONS: ImConversation[] = [
  groupTimeoutAbnormal,
  dmZhaoPersonal,
  groupWarehouseCasual,
  groupOutboundDone,
  ...EXTRA_CONVERSATIONS,
]

/** 档案与会话时间线对齐（奖罚可追溯） */
export const SEED_ARCHIVES: ArchiveRecord[] = [
  {
    id: 'ar-od-1',
    matterId: 'tk-wh-02',
    matterTitle: '出库 SO-8841 · 已结案',
    action: '建群',
    actorId: BUDDY_AI_ID,
    actorName: 'Buddy AI',
    targets: ['张仓管', '陈主管', '刘仓管'],
    channel: 'assistant',
    jobPack: 'warehouse',
    result: '定位 #m-out-0/#m-out-dx · 复核争议 · AI 开场建群',
    ts: atToday(7, 10),
    convId: 'im-g-out-done',
  },
  {
    id: 'ar-od-2',
    matterId: 'tk-wh-02',
    matterTitle: '出库 SO-8841 · 已结案',
    action: '补材料',
    actorId: 'c-liu',
    actorName: '刘仓管',
    targets: ['陈主管'],
    channel: 'im',
    jobPack: 'warehouse',
    result: '上传复核说明.docx + 货位照片',
    ts: atToday(7, 42),
    convId: 'im-g-out-done',
    evidenceRef: 'SO-8841-复核说明.docx',
  },
  {
    id: 'ar-od-3',
    matterId: 'tk-wh-02',
    matterTitle: '出库 SO-8841 · 已结案',
    action: '结论回写',
    actorId: 'c-chen',
    actorName: '陈主管',
    targets: ['张仓管', '刘仓管'],
    channel: 'im',
    jobPack: 'warehouse',
    result: '确认过账 · 任务→已完成',
    ts: atToday(8, 15),
    convId: 'im-g-out-done',
  },
  {
    id: 'ar-od-4',
    matterId: 'tk-wh-02',
    matterTitle: '出库 SO-8841 · 已结案',
    action: '归档',
    actorId: 'c-sun',
    actorName: '孙行政',
    targets: ['仓储中心'],
    channel: 'im',
    jobPack: 'admin_oa',
    result: '行政收档 · 准时结案记优秀',
    ts: atToday(8, 42),
    convId: 'im-g-out-done',
  },
  {
    id: 'ar-od-5',
    matterId: 'tk-wh-02',
    matterTitle: '出库 SO-8841 · 已结案',
    action: '办结',
    actorId: 'system',
    actorName: '系统',
    targets: ['仓储中心'],
    channel: 'system',
    jobPack: 'warehouse',
    result: '正常办结 · 场景群自动解散 · 普通行程已落档',
    ts: atToday(8, 43),
    convId: 'im-g-out-done',
  },
  {
    id: 'ar-od-6',
    matterId: 'tk-wh-02',
    matterTitle: '出库 SO-8841 · 已结案',
    action: '解散群',
    actorId: 'system',
    actorName: '系统',
    targets: ['张仓管', '陈主管', '刘仓管', '孙行政'],
    channel: 'system',
    jobPack: 'warehouse',
    result: '事结群散',
    ts: atToday(8, 43),
    convId: 'im-g-out-done',
  },
  {
    id: 'ar-rma-open',
    matterId: 'tk-wh-04',
    matterTitle: '退货 RMA-220 · AI推动',
    action: '建群',
    actorId: BUDDY_AI_ID,
    actorName: 'Buddy AI',
    targets: ['张仓管', '赵质检', '陈主管'],
    channel: 'assistant',
    jobPack: 'warehouse',
    result: '定位 #m-in-rma-cap/#m-in-rma-dx · AI 诊不断定责 · 建推动群',
    ts: ago({ hours: 30 }),
    convId: 'im-g-rma-timeout',
  },
  {
    id: 'ar-rma-1',
    matterId: 'tk-wh-04',
    matterTitle: '退货 RMA-220 · AI推动',
    action: '超时异常',
    actorId: 'system',
    actorName: '系统',
    targets: ['赵质检', '陈主管', '张仓管'],
    channel: 'system',
    jobPack: 'warehouse',
    result: '超 SLA 未闭环 · 群不解散 · 行政异常行程',
    ts: ago({ hours: 5 }),
    convId: 'im-g-rma-timeout',
    abnormal: true,
    evidenceRef: 'BOTTLENECK:责任归属',
  },
  {
    id: 'ar-rma-2',
    matterId: 'tk-wh-04',
    matterTitle: '退货 RMA-220 · AI推动',
    action: '同步助理',
    actorId: BUDDY_AI_ID,
    actorName: 'Buddy AI',
    targets: ['th-wh-rma'],
    channel: 'assistant',
    jobPack: 'warehouse',
    result: '定位 #m-in-rma-cap/#m-in-rma-dx · 超时挂起摘要已自动写入原助理线程',
    ts: ago({ hours: 5 }),
    convId: 'im-g-rma-timeout',
    abnormal: true,
  },
  ...EXTRA_ARCHIVES,
]

/** 行程记录：普通办结 + 超时行政异常（锁事锁人锁事件锁问题） */
export const SEED_JOURNEYS: JourneyRecord[] = [
  {
    id: 'jy-so8841',
    matterId: 'tk-wh-02',
    matterTitle: '出库 SO-8841 · 已结案',
    convId: 'im-g-out-done',
    convTitle: '出库 SO-8841 · 已结案',
    assistantThreadId: 'th-wh-outbound',
    level: 'normal',
    startedAt: atToday(7, 10),
    closedAt: atToday(8, 43),
    stakeholders: ['张仓管', '刘仓管', '陈主管', '孙行政'],
    problem: '拣货复核差异 1 件',
    processBrief:
      '助理入诊 #m-out-0 / 诊断 #m-out-dx → AI 开场建群 → 刘仓管拍照复核 → 上传复核说明 → 陈主管确认过账 → 行政收档 → 自动解散',
    conclusion: '差异关闭 · 已过账 · 准时结案记优秀 · 群已解散',
    bottleneckTags: ['复核差异'],
    jobPack: 'warehouse',
    evidenceRef: 'm-out-0',
    settleMode: 'auto',
    settledByName: 'Buddy AI',
    dissolveMode: 'auto',
    dissolvedByName: '系统',
  },
  {
    id: 'jy-rma220',
    matterId: 'tk-wh-04',
    matterTitle: '退货 RMA-220 · AI推动',
    convId: 'im-g-rma-timeout',
    convTitle: '退货 RMA-220 · AI推动',
    assistantThreadId: 'th-wh-rma',
    level: 'abnormal',
    startedAt: ago({ hours: 30 }),
    stakeholders: ['张仓管', '赵质检', '陈主管', '孙行政'],
    problem: '质检责任归属未对齐 · 超 SLA',
    processBrief:
      '助理入诊 #m-in-rma-cap / 诊断 #m-in-rma-dx → AI 开场定责失败 → 多方扯皮 → SLA 提醒/语音 → 超时挂起 · 步骤仍可继续',
    conclusion: '挂起中 · 警告已记 · 催办/补材料/回写仍可操作 · 待本周闭环',
    bottleneckTags: ['责任归属', '跨角色扯皮', 'SLA超时'],
    jobPack: 'warehouse',
    evidenceRef: 'ADMIN_ABNORMAL',
  },
  {
    id: 'jy-a17-open',
    matterId: 'tk-wh-01',
    matterTitle: '入库 · 华通五金 A-17 · AI推动',
    assistantThreadId: 'th-wh-inbound',
    level: 'normal',
    startedAt: atToday(10, 5),
    stakeholders: ['张仓管', '陈主管', '赵质检'],
    problem: '审批卡点 · AI 不能代签',
    processBrief: '助理入诊 #m-in-1 / 诊断 #m-in-6 → 建议锁事锁人 · 待当事人接受后建群',
    conclusion: '进行中 · 尚未建群',
    bottleneckTags: ['待审批', '待接受建群'],
    jobPack: 'warehouse',
    evidenceRef: 'm-in-1',
  },
  {
    id: 'jy-line2',
    matterId: 'tk-ws-02',
    matterTitle: '二号线异常 · AI推动',
    assistantThreadId: 'th-ws-board',
    level: 'normal',
    startedAt: ago({ minutes: 12 }),
    stakeholders: ['王班长', '张仓管', '陈主管', '赵质检'],
    problem: '缺料导致线体 3 待机 · AI 不能代认领',
    processBrief: '助理入诊 #m-bd-0 / 诊断 #m-bd-3 → 建议锁事锁人 · 待当事人接受后建群',
    conclusion: '进行中 · 尚未建群',
    bottleneckTags: ['缺料', '待接受建群'],
    jobPack: 'workshop',
    evidenceRef: 'm-bd-0',
  },
  ...EXTRA_JOURNEYS,
]

export const SEED_SLA: SlaPolicy[] = [
  {
    id: 'sla-approval',
    nodeLabel: '待审批',
    cycleHours: 2,
    autoRemind: true,
    autoSuggestGroup: true,
    smsUrge: true,
    voiceUrge: false,
    enabled: true,
    boundMatterId: 'tk-wh-01',
    boundMatterTitle: '入库 · 华通五金 A-17 · AI推动',
    targetNames: ['陈主管'],
    assistantThreadId: 'th-wh-inbound',
    jobPack: 'warehouse',
  },
  {
    id: 'sla-submit',
    nodeLabel: '提审待补材料',
    cycleHours: 4,
    autoRemind: true,
    autoSuggestGroup: false,
    smsUrge: false,
    voiceUrge: true,
    enabled: true,
    boundMatterId: 'tk-wh-04',
    boundMatterTitle: '退货 RMA-220 · AI推动',
    targetNames: ['赵质检', '陈主管'],
    assistantThreadId: 'th-wh-rma',
    jobPack: 'warehouse',
  },
]

/** 事结后解散冷静期（企业可配 · 默认 24h） */
export const SEED_DISSOLVE_POLICY: ImDissolvePolicy = {
  coolDownHours: 24,
  enabled: true,
}

/** S2 · 异常卡未认领时效（默认 0.5h，便于演示升级） */
export const SEED_ANDON_POLICY: ImAndonPolicy = {
  claimHours: 0.5,
  reassignHours: 0.5,
  enabled: true,
}

/** 快捷上传 Mock 素材（+ 面板） */
export const MOCK_UPLOAD_FILES = [
  {
    id: 'up-qc',
    label: '质检报告-A17-补页.pdf',
    fileName: '质检报告-A17-补页.pdf',
    fileSize: '268 KB',
    fileExt: 'PDF',
    caption: '已从赵质检处取得，转发陈主管',
  },
  {
    id: 'up-po',
    label: '采购单 PO-A17 扫描件.pdf',
    fileName: '采购单-PO-2026-0922-A17.pdf',
    fileSize: '512 KB',
    fileExt: 'PDF',
    caption: '采购单扫描件',
  },
  {
    id: 'up-xls',
    label: '入库差异表.xlsx',
    fileName: '入库差异表-A17.xlsx',
    fileSize: '44 KB',
    fileExt: 'XLSX',
    caption: '差异明细表',
  },
] as const

export const MOCK_UPLOAD_IMAGES = [
  { id: 'img-goods', scene: 'goods' as const, label: '货箱实物' },
  { id: 'img-receipt', scene: 'receipt' as const, label: '单据拍照' },
  { id: 'img-board', scene: 'board' as const, label: '产线看板' },
]
