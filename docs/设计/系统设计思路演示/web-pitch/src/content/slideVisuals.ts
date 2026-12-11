/**
 * 每页右栏主视觉素材（与全屏背景分工：背景氛围 / 右栏构图平衡）
 */
import type { PitchStepId } from './pitchSteps'

export type SlideVisualSpec = {
  src: string
  caption: string
  blend?: 'screen' | 'normal'
}

export const SLIDE_VISUALS: Record<PitchStepId, SlideVisualSpec> = {
  home: {
    src: '/bg/neural.jpg',
    caption: '开场',
    blend: 'screen',
  },
  cover: {
    src: '/bg/robot-clear.png',
    caption: '物理执行 · 机械臂',
    blend: 'screen',
  },
  traits: {
    src: '/bg/decor-factory-arms.jpg',
    caption: '系统的系统',
    blend: 'screen',
  },
  'ai-first': {
    src: '/bg/decor-ai-brain.jpg',
    caption: 'AI First',
    blend: 'screen',
  },
  'physical-ai': {
    src: '/bg/robot-clear.png',
    caption: '小孩隐喻 · 到物理',
    blend: 'screen',
  },
  evolution: {
    src: '/bg/decor-ai-brain.jpg',
    caption: '数据飞轮',
    blend: 'screen',
  },
  anchor: {
    src: '/bg/robot-arm.jpg',
    caption: '金蝶锚定',
    blend: 'normal',
  },
  progress: {
    src: '/bg/ai-circuit.jpg',
    caption: '已可演示',
    blend: 'normal',
  },
  avatar: {
    src: '/bg/decor-ai-brain.jpg',
    caption: '真·分身',
    blend: 'screen',
  },
  close: {
    src: '/bg/robot-clear.png',
    caption: '致谢',
    blend: 'screen',
  },
}
