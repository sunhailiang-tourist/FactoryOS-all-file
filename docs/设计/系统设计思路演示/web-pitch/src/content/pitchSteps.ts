/**
 * 路演步骤真源（一步一屏 · 标题即故事）
 * 首页一句话开场；封面即「是什么」
 */

export type PitchStepId =
  | 'home'
  | 'cover'
  | 'traits'
  | 'ai-first'
  | 'physical-ai'
  | 'evolution'
  | 'anchor'
  | 'progress'
  | 'avatar'
  | 'close'

export type PitchStep = {
  id: PitchStepId
  short: string
  chapter: string
  title: string
  thesis: string
  bridge?: string
}

export const PITCH_STEPS: PitchStep[] = [
  {
    id: 'home',
    short: '首页',
    chapter: '00',
    title: '我们正在基于最新的技术，对未来的预判去踩出一条没人走过的路...',
    thesis: '',
  },
  {
    id: 'cover',
    short: '是什么',
    chapter: '01',
    title: '面向物理 AI 世界的制造业垂直 Agent -> 模型',
    thesis: '',
  },
  {
    id: 'traits',
    short: '特点',
    chapter: '02',
    title: '特点是什么',
    thesis: '面向 AI 设计，锚定物理AI生产场景',
    bridge: '特点背后，是同一条设计思想',
  },
  {
    id: 'ai-first',
    short: '核心思想',
    chapter: '03',
    title: '核心思想：AI First',
    thesis: '',
    bridge: 'AI First 之后，终点为何对准物理执行',
  },
  {
    id: 'physical-ai',
    short: '物理 AI',
    chapter: '04',
    title: '为什么面向物理 AI',
    thesis: '',
    bridge: '理念落地，靠可执行的演化路径',
  },
  {
    id: 'evolution',
    short: '演化流程',
    chapter: '05',
    title: '演化流程',
    thesis: '',
    bridge: '路径清楚后，看阶段一怎么打',
  },
  {
    id: 'anchor',
    short: '阶段一',
    chapter: '06',
    title: '阶段一怎么打',
    thesis: '锚定“金蝶”逆向ERP功能素材，钉钉为OA功能素材。先宽后深。',
  },
  {
    id: 'progress',
    short: '已做到',
    chapter: '07',
    title: '我们已经做到哪',
    thesis: '形态可演 · 逆向可操作 · 调度策略研发中',
  },
  {
    id: 'avatar',
    short: '真·分身',
    chapter: '08',
    title: '真·数字分身（设计中）',
    thesis: 'C 端蒸馏自己；开通 B 后按职位挂载调度能力',
  },
  {
    id: 'close',
    short: '致谢',
    chapter: '09',
    title: '谢谢您宝贵的时间！',
    thesis: '',
  },
]
