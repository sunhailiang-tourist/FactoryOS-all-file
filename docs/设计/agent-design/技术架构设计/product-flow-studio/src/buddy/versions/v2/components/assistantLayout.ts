/**
 * 助理消息版式解析 — 把长纯文本拆成可读块（同步卡 / 叙事 / 待办 / 段落）
 * 上游：MessageBubble · 下游：卡片化渲染
 */
export type SyncTone = 'normal' | 'warn' | 'ok'

export type AssistBlock =
  | { type: 'lead'; text: string }
  | {
      type: 'sync'
      tone: SyncTone
      title: string
      rows: { k: string; v: string }[]
      note?: string
      actionHint?: string
      matterTitle?: string
      groupTitle?: string
    }
  | {
      type: 'story'
      lead?: string
      sections: { label: string; body: string; list?: string[] }[]
      status?: string
      tip?: string
    }
  | { type: 'task'; title: string; lines: string[] }
  | { type: 'bullets'; items: string[] }
  | { type: 'para'; text: string }
  | { type: 'note'; text: string }

const SYNC_RE = /^【(协同进度同步|对账内结|查结)/
const STORY_LABELS = ['起因', '过程', '当事人', '时间点', '结果/现状', '结果', '现状', '对齐建群初衷', '结论/缺口']

function syncTone(title: string): SyncTone {
  if (/超时|异常|失败/.test(title)) return 'warn'
  if (/办结|完成|关闭|内结|查结|不建群/.test(title)) return 'ok'
  return 'normal'
}

function stripOuterParens(s: string) {
  const t = s.trim()
  if (t.startsWith('（') && t.endsWith('）')) return t.slice(1, -1)
  if (t.startsWith('(') && t.endsWith(')')) return t.slice(1, -1)
  return t
}

function extractMatterTitle(text: string): string | undefined {
  const m = text.match(/事项「([^」]+)」/)
  return m?.[1]
}

function extractGroupTitle(text: string): string | undefined {
  const m = text.match(/协同群「([^」]+)」/)
  return m?.[1]
}

function parseKvLine(line: string): { k: string; v: string } | null {
  const m = line.match(/^([\u4e00-\u9fa5A-Za-z0-9/]{1,8})[：:]\s*(.+)$/)
  if (!m) return null
  return { k: m[1]!, v: m[2]! }
}

function isBullet(line: string) {
  return /^[·•\-–—]\s+/.test(line) || /^\d+[\.、]\s*/.test(line)
}

function bulletText(line: string) {
  return line.replace(/^[·•\-–—]\s+/, '').replace(/^\d+[\.、]\s*/, '')
}

/** 协同同步卡 */
function parseSync(text: string): AssistBlock[] | null {
  const lines = text.split('\n').map((l) => l.trim()).filter(Boolean)
  if (!lines.length || !SYNC_RE.test(lines[0]!)) return null

  const title = lines[0]!.replace(/^【|】$/g, '')
  const rows: { k: string; v: string }[] = []
  let note: string | undefined
  let actionHint: string | undefined
  let matterTitle: string | undefined
  let groupTitle: string | undefined

  for (const line of lines.slice(1)) {
    if (/^（AI 已感知|^\(AI /.test(line) || line.includes('AI 已感知协同进度')) {
      note = stripOuterParens(line)
      groupTitle = extractGroupTitle(line) ?? groupTitle
      matterTitle = extractMatterTitle(line) ?? matterTitle
      continue
    }
    if (/可点「沟通」|进入「.+」群|带核心信息回问/.test(line)) {
      actionHint = line
      groupTitle = extractGroupTitle(line) ?? groupTitle
      matterTitle = extractMatterTitle(line) ?? matterTitle
      continue
    }
    const kv = parseKvLine(line)
    if (kv) {
      rows.push(kv)
      if (!/内结|不建群/.test(title)) {
        if (kv.k === '协同群') groupTitle = kv.v.replace(/#im-g-.*$/, '').trim()
        if (kv.k === '事项' || kv.k === '工作记录') matterTitle = kv.v
      }
      continue
    }
    rows.push({ k: '说明', v: line })
  }

  return [
    {
      type: 'sync',
      tone: syncTone(title),
      title,
      rows,
      note,
      actionHint,
      matterTitle,
      groupTitle,
    },
  ]
}

/** 来龙去脉叙事卡 */
function parseStory(text: string): AssistBlock[] | null {
  if (!/【起因】|【过程】|【当事人】/.test(text)) return null
  const lines = text.split('\n')
  let lead = ''
  const sections: { label: string; body: string; list?: string[] }[] = []
  let cur: { label: string; body: string; list: string[] } | null = null
  let status: string | undefined
  const tips: string[] = []

  const flush = () => {
    if (!cur) return
    sections.push({
      label: cur.label,
      body: cur.body,
      list: cur.list.length ? cur.list : undefined,
    })
    cur = null
  }

  for (const raw of lines) {
    const t = raw.trim()
    const labelHit = STORY_LABELS.find((lb) => t.startsWith(`【${lb}】`))
    if (labelHit) {
      flush()
      const rest = t.replace(`【${labelHit}】`, '').trim()
      cur = { label: labelHit, body: rest, list: [] }
      continue
    }
    if (cur && isBullet(t)) {
      cur.list.push(bulletText(t))
      continue
    }
    if (cur && t && !t.startsWith('【') && !/^当前状态/.test(t)) {
      if (cur.list.length) cur.list.push(t)
      else cur.body = cur.body ? `${cur.body}\n${t}` : t
      continue
    }
    flush()
    if (!t) continue
    if (/^当前状态/.test(t)) {
      status = t.replace(/^当前状态[：:]\s*/, '')
      continue
    }
    if (/你可以告诉我|我会根据你的反馈|若仍阻塞|不会自动建群/.test(t)) {
      tips.push(t)
      continue
    }
    if (!sections.length) lead = lead ? `${lead}\n${t}` : t
    else tips.push(t)
  }
  flush()

  if (!sections.length) return null
  return [
    {
      type: 'story',
      lead: lead || undefined,
      sections,
      status,
      tip: tips.length ? tips.join('\n') : undefined,
    },
  ]
}

/** 待我确认任务卡 */
function parseTaskPrompt(text: string): AssistBlock[] | null {
  const m = text.match(/任务「([^」]+)」待你确认/)
  if (!m) return null
  const lines = text
    .split('\n')
    .map((l) => l.trim())
    .filter((l) => l && !l.includes(`任务「${m[1]}」待你确认`))
  return [{ type: 'task', title: m[1]!, lines }]
}

/** 通用段落 / 列表 / 旁注 */
function parseGeneric(text: string): AssistBlock[] {
  const lines = text.split('\n')
  const out: AssistBlock[] = []
  let para: string[] = []
  let bullets: string[] = []

  const flushPara = () => {
    if (!para.length) return
    out.push({ type: 'para', text: para.join('\n') })
    para = []
  }
  const flushBullets = () => {
    if (!bullets.length) return
    out.push({ type: 'bullets', items: bullets })
    bullets = []
  }

  for (const raw of lines) {
    const line = raw.trimEnd()
    const t = line.trim()
    if (!t) {
      flushBullets()
      flushPara()
      continue
    }
    if (/^（.+）$/.test(t) || /^\(.+\)$/.test(t) || t.startsWith('（AI ')) {
      flushBullets()
      flushPara()
      out.push({ type: 'note', text: stripOuterParens(t) })
      continue
    }
    if (isBullet(t)) {
      flushPara()
      bullets.push(bulletText(t))
      continue
    }
    flushBullets()
    para.push(t)
  }
  flushBullets()
  flushPara()
  return out.length ? out : [{ type: 'para', text }]
}

/** 入口：按内容形态选版式 */
export function parseAssistantText(text: string): AssistBlock[] {
  const trimmed = text.replace(/\r\n/g, '\n').trim()
  if (!trimmed) return []
  return (
    parseSync(trimmed) ||
    parseStory(trimmed) ||
    parseTaskPrompt(trimmed) ||
    parseGeneric(trimmed)
  )
}
