/**
 * 数据流转氛围层（轻量粒子）
 * 业务：舞台背景动效；上游：App；下游：纯视觉
 */
import { motion } from 'framer-motion'

const dots = Array.from({ length: 12 }, (_, i) => i)

export function FlowParticles() {
  return (
    <div className="fx-particles" aria-hidden>
      {dots.map((i) => (
        <motion.span
          key={i}
          className="fx-particles__dot"
          style={{
            left: `${8 + ((i * 7) % 84)}%`,
            top: `${12 + ((i * 11) % 70)}%`,
          }}
          animate={{
            y: [0, -18, 0],
            opacity: [0.15, 0.55, 0.15],
          }}
          transition={{
            duration: 4 + (i % 5),
            repeat: Infinity,
            delay: i * 0.25,
            ease: 'easeInOut',
          }}
        />
      ))}
    </div>
  )
}
