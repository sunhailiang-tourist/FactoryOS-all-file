/**
 * 路演翻页态
 * 业务：一步一屏导航；上游：键盘/按钮；下游：PitchShell / StepView
 */
import { create } from 'zustand'
import { PITCH_STEPS } from '../content/pitchSteps'

type PitchState = {
  index: number
  setIndex: (index: number) => void
  next: () => void
  prev: () => void
}

export const usePitchStore = create<PitchState>((set, get) => ({
  index: 0,
  setIndex: (index) =>
    set({
      index: Math.max(0, Math.min(PITCH_STEPS.length - 1, index)),
    }),
  next: () => {
    const { index } = get()
    if (index < PITCH_STEPS.length - 1) set({ index: index + 1 })
  },
  prev: () => {
    const { index } = get()
    if (index > 0) set({ index: index - 1 })
  },
}))
