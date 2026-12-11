/**
 * 幻灯片壳 · 内容居中大气（背景层不碰）
 * 校验点：主信息必须在视口几何中心带，禁止角落堆字
 */
import { AnimatePresence, motion } from 'framer-motion'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import { useEffect, type ReactNode } from 'react'
import { PITCH_STEPS } from '../../content/pitchSteps'
import { usePitchStore } from '../../store/pitchStore'

type Props = { children: ReactNode }

export function StepChrome({ children }: Props) {
  const index = usePitchStore((s) => s.index)
  const next = usePitchStore((s) => s.next)
  const prev = usePitchStore((s) => s.prev)
  const step = PITCH_STEPS[index]
  const progress = ((index + 1) / PITCH_STEPS.length) * 100
  const atStart = index === 0
  const atEnd = index === PITCH_STEPS.length - 1
  const isHome = step.id === 'home'
  const isCover = step.id === 'cover'
  const isTraits = step.id === 'traits'
  const isAiFirst = step.id === 'ai-first'
  const isPhysicalAi = step.id === 'physical-ai'
  const isEvolution = step.id === 'evolution'
  const isAnchor = step.id === 'anchor'
  const isProgress = step.id === 'progress'
  const isAvatar = step.id === 'avatar'
  const isClose = step.id === 'close'
  /** 多页：去掉角标 */
  const hideTag =
    isHome ||
    isTraits ||
    isAiFirst ||
    isPhysicalAi ||
    isEvolution ||
    isAnchor ||
    isProgress ||
    isAvatar ||
    isClose
  /** 多页：去掉「下一拍」 */
  const hideBridge =
    isHome ||
    isTraits ||
    isAiFirst ||
    isPhysicalAi ||
    isEvolution ||
    isAnchor ||
    isProgress ||
    isAvatar ||
    isClose

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') {
        e.preventDefault()
        next()
      }
      if (e.key === 'ArrowLeft' || e.key === 'PageUp') {
        e.preventDefault()
        prev()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [next, prev])

  return (
    <div className="deck">
      <div className="deck__progress" aria-hidden>
        <motion.div
          className="deck__progress-fill"
          animate={{ width: `${progress}%` }}
          transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
        />
      </div>

      <div className="deck__chrome-top">
        <span>系统设计思路</span>
        <span>
          {String(index + 1).padStart(2, '0')}
          <i>/</i>
          {String(PITCH_STEPS.length).padStart(2, '0')}
        </span>
      </div>

      <button
        type="button"
        className="deck__nav deck__nav--prev"
        onClick={prev}
        disabled={atStart}
        aria-label="上一张"
      >
        <span className="deck__nav-orb">
          <span className="deck__nav-ring" />
          <span className="deck__nav-ring deck__nav-ring--delay" />
          <span className="deck__nav-core">
            <ChevronLeft size={40} strokeWidth={1.7} />
          </span>
        </span>
      </button>
      <button
        type="button"
        className="deck__nav deck__nav--next"
        onClick={next}
        disabled={atEnd}
        aria-label="下一张"
      >
        <span className="deck__nav-orb">
          <span className="deck__nav-ring" />
          <span className="deck__nav-ring deck__nav-ring--delay" />
          <span className="deck__nav-core">
            <ChevronRight size={40} strokeWidth={1.7} />
          </span>
        </span>
      </button>

      <main className="deck__stage">
        <AnimatePresence mode="wait">
          <motion.article
            key={step.id}
            className={`deck__center ${isHome ? 'is-home' : ''} ${isCover ? 'is-cover' : ''} ${isTraits ? 'is-traits' : ''} ${isAiFirst ? 'is-ai-first' : ''} ${isPhysicalAi ? 'is-physical-ai' : ''} ${isEvolution ? 'is-evolution' : ''}`}
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -12 }}
            transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
          >
            {isHome ? (
              <div className="deck__home-stack">
                <p className="deck__home-line">{step.title}</p>
              </div>
            ) : isCover ? (
              <div className="deck__cover-stack">
                <h1 className="deck__h1">是什么？</h1>
                <p className="deck__cover-l2-line">{step.title}</p>
              </div>
            ) : (
              <>
                <header className="deck__center-head">
                  {!hideTag ? (
                    <p className="deck__tag">
                      <em>{step.chapter}</em>
                      {step.short}
                    </p>
                  ) : null}
                  <h1 className="deck__h1">{step.title}</h1>
                  {step.thesis ? (
                    <p className="deck__thesis">{step.thesis}</p>
                  ) : null}
                </header>
                <div className="deck__center-body">{children}</div>
                {step.bridge && !hideBridge ? (
                  <p className="deck__next">下一拍 · {step.bridge}</p>
                ) : null}
              </>
            )}
          </motion.article>
        </AnimatePresence>
      </main>
    </div>
  )
}
