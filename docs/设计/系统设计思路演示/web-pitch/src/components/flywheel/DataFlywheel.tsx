/**
 * 数据飞轮 / 轮盘示意
 * 业务：闭环流转演示；上游：飞轮舞台；下游：动效层
 */
import { motion } from 'framer-motion'
import {
  Bot,
  Database,
  type LucideIcon,
  RefreshCw,
  Sparkles,
  Users,
  Workflow,
} from 'lucide-react'

export type FlywheelSegment = {
  id: string
  label: string
  icon: LucideIcon
}

const DEFAULT_SEGMENTS: FlywheelSegment[] = [
  { id: 'post', label: '岗位参数', icon: Users },
  { id: 'machine', label: '机器参数', icon: Database },
  { id: 'algo', label: '能力算法', icon: Sparkles },
  { id: 'analysis', label: '数据分析', icon: RefreshCw },
]

/** 2B 下方小飞轮三条 */
export const AGENT_MINI_SEGMENTS: FlywheelSegment[] = [
  { id: 'func', label: '功能数据', icon: Database },
  { id: 'schedule', label: '调度算法', icon: Workflow },
  { id: 'strategy', label: 'AI驱动策略', icon: Bot },
]

type Props = {
  /** 路径主飞轮压缩态 */
  compact?: boolean
  /** 2B 下方迷你飞轮 */
  mini?: boolean
  segments?: FlywheelSegment[]
  title?: string
  subtitle?: string | null
}

export function DataFlywheel({
  compact = false,
  mini = false,
  segments = DEFAULT_SEGMENTS,
  title = '数据飞轮',
  subtitle,
}: Props) {
  const radius = mini ? 88 : compact ? 128 : 110 /* mini 再 ×1.3 */
  const iconSize = mini ? 20 : compact ? 18 : 16
  const resolvedSubtitle =
    subtitle === undefined
      ? compact
        ? '（岗位经验）'
        : mini
          ? null
          : segments.map((s) => s.label).join(' → ')
      : subtitle

  return (
    <div
      className={`panel-flywheel${compact ? ' is-compact' : ''}${mini ? ' is-mini' : ''}`}
    >
      <motion.div
        className="panel-flywheel__ring"
        animate={{ rotate: 360 }}
        transition={{ duration: mini ? 18 : 28, ease: 'linear', repeat: Infinity }}
      >
        {segments.map((s, i) => {
          const angle = (i / segments.length) * 360
          const Icon = s.icon
          return (
            <div
              key={s.id}
              className="panel-flywheel__seg"
              style={{ transform: `rotate(${angle}deg) translateY(-${radius}px)` }}
            >
              <div
                className="panel-flywheel__chip"
                style={{ transform: `rotate(-${angle}deg)` }}
              >
                <Icon size={iconSize} />
                <span>{s.label}</span>
              </div>
            </div>
          )
        })}
      </motion.div>
      <div className="panel-flywheel__core">
        <span>{title}</span>
        {resolvedSubtitle ? <small>{resolvedSubtitle}</small> : null}
      </div>
    </div>
  )
}
