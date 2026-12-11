/**
 * 居中内容块（标题已在壳层居中展示；此处只放本页展开信息）
 */
import { motion, type Variants } from 'framer-motion'
import {
  Boxes,
  Brain,
  Database,
  Factory,
  Fingerprint,
  Layers,
  MessageSquare,
  Radar,
  Target,
  Users,
  Workflow,
  Zap,
} from 'lucide-react'
import type { PitchStepId } from '../../content/pitchSteps'
import { AGENT_MINI_SEGMENTS, DataFlywheel } from '../flywheel/DataFlywheel'

const fade: Variants = {
  hidden: { opacity: 0, y: 10 },
  show: (i: number) => ({
    opacity: 1,
    y: 0,
    transition: { delay: 0.05 * i, duration: 0.35, ease: 'easeOut' },
  }),
}

export function StepHome() {
  return null
}

export function StepCover() {
  return null
}

export function StepTraits() {
  const items = [
    { icon: Brain, t: '面向 AI 设计', d: '接口、流程、数据形态先服务 Agent' },
    { icon: Layers, t: '系统的系统', d: '传统软件降维成可编排材料' },
    { icon: Factory, t: '为物理AI做储备', d: '岗位可从人切换到机器人' },
    { icon: Zap, t: '能力随模型涨', d: '上限跟 AI 走，不锁死功能表' },
  ]
  return (
    <div className="cblock cblock__g4">
      {items.map((it, i) => {
        const Icon = it.icon
        return (
          <motion.article
            key={it.t}
            custom={i}
            variants={fade}
            initial="hidden"
            animate="show"
          >
            <Icon size={23} />
            <h3>{it.t}</h3>
            <p>{it.d}</p>
          </motion.article>
        )
      })}
    </div>
  )
}

export function StepAiFirst() {
  const rows = [
    { bad: '旧软件挂个聊天框', good: '第一阶段首先是个agent学业务，学调度，学调优，学组装' },
    { bad: '以人为第一用户堆菜单', good: '会说话，拍照，拍视频就能精准调度业务' },
    { bad: '壁垒 = 功能表', good: '全类制造业系统材料，精湛的调度算法，岗位经验的数据飞轮' },
    { bad: 'Physical AI 以后再说', good: '从第一天就开始为物理AI模型做数据和能力储备' },
  ]
  return (
    <div className="cblock">
      <p className="cblock__note">
        是AI Native但强于AI Native因为我们设计这套系统时不在考虑人类，也不应该再考虑
      </p>
      <div className="cblock__matrix">
        {rows.map((r, i) => (
          <motion.div
            key={r.bad}
            custom={i}
            variants={fade}
            initial="hidden"
            animate="show"
          >
            <div>
              <em>误读</em>
              <p>{r.bad}</p>
            </div>
            <span>→</span>
            <div>
              <em>立点</em>
              <p>{r.good}</p>
            </div>
          </motion.div>
        ))}
      </div>
    </div>
  )
}

export function StepPhysicalAi() {
  return (
    <div className="cblock cblock--answer">
      <motion.p
        className="cblock__answer"
        variants={fade}
        initial="hidden"
        animate="show"
        custom={0}
      >
        云端AI是大脑，而真正触达世界改造这个世界的是大脑支配着躯干进行的。所以我们坚信，物理AI才能真正改变世界的起点。
      </motion.p>
    </div>
  )
}

export function StepEvolution() {
  const flow = [
    { kind: 'card' as const, icon: MessageSquare, t: '2C 引流', d: '习惯入口 · 真·分身设想' },
    {
      kind: 'agent' as const,
      icon: Factory,
      t: '2B 制造 Agent',
      d: '当前核心战场',
      now: true,
    },
    { kind: 'flywheel' as const, t: '数据飞轮' },
    {
      kind: 'card' as const,
      icon: Brain,
      t: '制造业模型',
      d: '支配 Physical AI',
      goal: true,
    },
  ]
  return (
    <div className="cblock">
      <div className="cblock__evo-path" aria-label="演化路径">
        {flow.flatMap((f, i) => {
          const node =
            f.kind === 'flywheel' ? (
              <motion.article
                key={f.t}
                className="is-flywheel"
                custom={i}
                variants={fade}
                initial="hidden"
                animate="show"
              >
                <DataFlywheel compact />
              </motion.article>
            ) : f.kind === 'agent' ? (
              <motion.div
                key={f.t}
                className="cblock__evo-agent"
                custom={i}
                variants={fade}
                initial="hidden"
                animate="show"
              >
                <article className="is-on">
                  <div className="cblock__top">
                    <f.icon size={18} />
                    <em>进行中</em>
                  </div>
                  <h3>{f.t}</h3>
                  <p>{f.d}</p>
                </article>
                <span className="cblock__evo-arrow cblock__evo-arrow--down" aria-hidden>
                  <span className="cblock__evo-arrow-shaft" />
                  <span className="cblock__evo-arrow-head" />
                </span>
                <div className="cblock__evo-mini-flywheel" aria-label="2B Agent 能力飞轮">
                  <DataFlywheel
                    mini
                    segments={AGENT_MINI_SEGMENTS}
                    title="Agent"
                    subtitle={null}
                  />
                </div>
              </motion.div>
            ) : (
              <motion.article
                key={f.t}
                className={'goal' in f && f.goal ? 'is-goal' : undefined}
                custom={i}
                variants={fade}
                initial="hidden"
                animate="show"
              >
                <div className="cblock__top">
                  <f.icon size={18} />
                </div>
                <h3>{f.t}</h3>
                <p>{f.d}</p>
              </motion.article>
            )
          if (i >= flow.length - 1) return [node]
          return [
            node,
            <span key={`arrow-${f.t}`} className="cblock__evo-arrow" aria-hidden>
              <span className="cblock__evo-arrow-shaft" />
              <span className="cblock__evo-arrow-head" />
            </span>,
          ]
        })}
      </div>
    </div>
  )
}

export function StepAnchor() {
  const items = [
    {
      icon: Boxes,
      t: 'AI逆向系统',
      d: '基于最新的AI逆向技术去搭建逆向体统迅速转换素材',
      on: true,
    },
    {
      icon: Workflow,
      t: '数据治理调度策略',
      d: '产出的功能素材怎么注册给AI？怎么优化调度算法的精度？',
    },
    {
      icon: Target,
      t: '销售先行',
      d: '时刻探知真实市场需求和技术水准',
    },
    {
      icon: Users,
      t: 'FDE',
      d: 'FDE深入客户生产端取真实数据为项目后续提供真实场景数据',
    },
  ]
  return (
    <div className="cblock">
      <div className="cblock__g2">
        {items.map((it, i) => {
          const Icon = it.icon
          return (
            <motion.article
              key={it.t}
              className={it.on ? 'is-on' : undefined}
              custom={i}
              variants={fade}
              initial="hidden"
              animate="show"
            >
              <Icon size={20} />
              <h3>{it.t}</h3>
              <p>{it.d}</p>
            </motion.article>
          )
        })}
      </div>
    </div>
  )
}

export function StepProgress() {
  const items = [
    { icon: Fingerprint, t: '初期客户端形态', s: '可演示', d: '客户终端流程 Demo' },
    {
      icon: Database,
      t: 'AI逆向系统',
      s: '可操作',
      d: 'web端全能逆向体系进度60%',
    },
    {
      icon: Radar,
      t: 'AI调度策略',
      s: '研发中',
      d: 'AI注册机制，调度方式，参数形态进度30%',
    },
  ]
  return (
    <div className="cblock cblock__g3">
      {items.map((it, i) => {
        const Icon = it.icon
        return (
          <motion.article
            key={it.t}
            custom={i}
            variants={fade}
            initial="hidden"
            animate="show"
          >
            <div className="cblock__top">
              <Icon size={16} />
              <em>{it.s}</em>
            </div>
            <h3>{it.t}</h3>
            <p>{it.d}</p>
          </motion.article>
        )
      })}
    </div>
  )
}

export function StepAvatar() {
  return (
    <div className="cblock cblock__g2">
      <motion.article custom={0} variants={fade} initial="hidden" animate="show">
        <h3>纯 C</h3>
        <p>蒸馏自己的数字分身，真能帮他做事。</p>
      </motion.article>
      <motion.article
        className="is-on"
        custom={1}
        variants={fade}
        initial="hidden"
        animate="show"
      >
        <h3>开通 B</h3>
        <p>按职位挂载调度能力，同一分身垂直发力。</p>
      </motion.article>
    </div>
  )
}

export function StepClose() {
  return null
}

export function renderStep(id: PitchStepId) {
  switch (id) {
    case 'home':
      return <StepHome />
    case 'cover':
      return <StepCover />
    case 'traits':
      return <StepTraits />
    case 'ai-first':
      return <StepAiFirst />
    case 'physical-ai':
      return <StepPhysicalAi />
    case 'evolution':
      return <StepEvolution />
    case 'anchor':
      return <StepAnchor />
    case 'progress':
      return <StepProgress />
    case 'avatar':
      return <StepAvatar />
    case 'close':
      return <StepClose />
  }
}
