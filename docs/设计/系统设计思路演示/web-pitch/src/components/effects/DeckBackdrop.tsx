/**
 * 全屏背景 · 锁死最初版本轮换与强度，禁止再改素材/压暗策略
 */
import { AnimatePresence, motion } from 'framer-motion'
import { PITCH_STEPS } from '../../content/pitchSteps'
import { usePitchStore } from '../../store/pitchStore'

/** 最初落地的全屏背景组合 —— 冻结 */
const SCENES = [
  { bg: '/bg/robot-factory.jpg', side: '/bg/robot-clear.png', sidePos: 'right' as const },
  { bg: '/bg/robot-arm.jpg', side: '/bg/decor-ai-brain.jpg', sidePos: 'left' as const },
  { bg: '/bg/ai-circuit.jpg', side: '/bg/decor-factory-arms.jpg', sidePos: 'right' as const },
  { bg: '/bg/neural.jpg', side: '/bg/decor-robot-arm.jpg', sidePos: 'left' as const },
  { bg: '/bg/factory-auto.jpg', side: '/bg/decor-ai-brain.jpg', sidePos: 'right' as const },
  { bg: '/bg/decor-factory-arms.jpg', side: '/bg/robot-clear.png', sidePos: 'left' as const },
] as const

export function DeckBackdrop() {
  const index = usePitchStore((s) => s.index)
  const scene = SCENES[index % SCENES.length]
  const isTraits = PITCH_STEPS[index]?.id === 'traits'

  return (
    <div className="deck-bg" aria-hidden>
      <AnimatePresence mode="sync">
        <motion.div
          key={`bg-${index}`}
          className="deck-bg__photo"
          style={{ backgroundImage: `url(${scene.bg})` }}
          initial={{ opacity: 0, scale: 1.06 }}
          animate={{ opacity: 1, scale: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.85, ease: [0.22, 1, 0.36, 1] }}
        />
      </AnimatePresence>
      <div className="deck-bg__veil" />
      <div className="deck-bg__vignette" />
      <motion.img
        key={`side-${index}`}
        className={`deck-bg__decor deck-bg__decor--${scene.sidePos}${isTraits ? ' is-traits-decor' : ''}`}
        src={scene.side}
        alt=""
        initial={{ opacity: 0 }}
        animate={{ opacity: 0.48 }}
        transition={{ duration: 0.8 }}
      />
      <div className="deck-bg__scan" />
    </div>
  )
}
