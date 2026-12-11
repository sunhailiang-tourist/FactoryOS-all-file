/**
 * 可添加注释的进度条
 * 业务：路演里程碑叙事；上游：进度舞台；下游：仅展示
 */
import { motion } from 'framer-motion'
import { MessageSquareText } from 'lucide-react'

export type ProgressNote = {
  /** 0–100 位置 */
  at: number
  /** 注释文案 */
  text: string
}

type Props = {
  /** 当前进度 0–100 */
  value: number
  /** 里程碑注释 */
  notes?: ProgressNote[]
  /** 标题 */
  label?: string
}

const demoNotes: ProgressNote[] = [
  { at: 15, text: '材料齐' },
  { at: 40, text: '规划确认' },
  { at: 70, text: '核心闭环' },
  { at: 100, text: '可路演' },
]

export function AnnotatedProgress({
  value = 42,
  notes = demoNotes,
  label = '产品落地进度',
}: Props) {
  return (
    <div className="panel-progress">
      <div className="panel-progress__head">
        <span>{label}</span>
        <strong>{value}%</strong>
      </div>
      <div className="panel-progress__track" role="progressbar" aria-valuenow={value}>
        <motion.div
          className="panel-progress__fill"
          initial={{ width: 0 }}
          animate={{ width: `${value}%` }}
          transition={{ duration: 1.1, ease: [0.22, 1, 0.36, 1] }}
        />
        {notes.map((n) => (
          <div
            key={n.at}
            className="panel-progress__note"
            style={{ left: `${n.at}%` }}
            title={n.text}
          >
            <span className="panel-progress__dot" />
            <span className="panel-progress__tip">
              <MessageSquareText size={12} />
              {n.text}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}
