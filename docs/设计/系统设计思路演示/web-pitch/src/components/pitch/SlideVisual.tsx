/**
 * 幻灯片右栏主视觉（占版心约 46%，与左栏对齐）
 */
import { motion } from 'framer-motion'
import { SLIDE_VISUALS } from '../../content/slideVisuals'
import type { PitchStepId } from '../../content/pitchSteps'

export function SlideVisual({ id }: { id: PitchStepId }) {
  const v = SLIDE_VISUALS[id]
  return (
    <motion.aside
      className="slide-visual"
      key={id}
      initial={{ opacity: 0, x: 24 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
    >
      <div className="slide-visual__frame">
        <div className="slide-visual__glow" />
        <img
          src={v.src}
          alt=""
          className={v.blend === 'screen' ? 'is-screen' : undefined}
        />
        <div className="slide-visual__grid" aria-hidden />
      </div>
      <p className="slide-visual__cap">{v.caption}</p>
    </motion.aside>
  )
}
