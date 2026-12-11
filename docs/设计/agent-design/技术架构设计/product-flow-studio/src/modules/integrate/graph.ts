/**
 * 联动演示 — 四模块盒 + 端口联线（不画模块内部细节）
 * 业务含义：合在一起时只看跨模块关系与禁止边
 */
import { LINK_PORTS } from '../../shared/contracts/ports'
import { e, n, type E, type N } from '../../shared/graphKit'

/** 模块中心坐标 */
const POS = {
  agents: { x: 380, y: 40 },
  admin: { x: 40, y: 260 },
  desktop: { x: 380, y: 260 },
  app: { x: 720, y: 260 },
} as const

export const integrateNodes: N[] = [
  n('mod-agents', POS.agents.x, POS.agents.y, {
    code: '模块1',
    title: 'Agent 阵容',
    summary: '肢解 · 算法 · 接待/拼装/执行 · 内核',
    input: '原料 · TaskJob',
    output: 'Skill · Affinity · Result',
    layer: 'agents',
  }, 240),
  n('mod-admin', POS.admin.x, POS.admin.y, {
    code: '模块2',
    title: '管理端',
    summary: '策略 · 冻结 · Catalog · 探针',
    input: 'Skill · Affinity · 部署回写',
    output: 'Catalog · Affinity只读',
    layer: 'admin',
  }, 240),
  n('mod-desktop', POS.desktop.x, POS.desktop.y, {
    code: '模块3',
    title: '桌面端',
    summary: '办公 · SOP · 企业拼装 · 重任务',
    input: 'Catalog · Affinity',
    output: 'TaskJob · 部署集',
    layer: 'desktop',
  }, 240),
  n('mod-app', POS.app.x, POS.app.y, {
    code: '模块4',
    title: 'App 端',
    summary: '留痕 · 取结果 · 轻任务',
    input: 'Progress · ResultRef · 端标签',
    output: '轻 Confirm',
    layer: 'app',
  }, 240),
  n('mod-story', 380, 480, {
    code: '黄金路径',
    title: '联动演示剧本',
    summary: '货架上架→桌面开通/拼装→PC跑任务→App取结果；App重发起被拒',
    layer: 'port',
  }, 400),
]

const moduleNodeId: Record<string, string> = {
  agents: 'mod-agents',
  admin: 'mod-admin',
  desktop: 'mod-desktop',
  app: 'mod-app',
}

export const integrateEdges: E[] = [
  ...LINK_PORTS.map((p) =>
    e(
      p.id,
      moduleNodeId[p.from],
      moduleNodeId[p.to],
      {
        payloadId: p.id,
        payload: p.payload,
        forbidden: p.forbidden,
      },
    ),
  ),
  e('story-a', 'mod-admin', 'mod-story', { payload: '① Catalog 就绪' }),
  e('story-b', 'mod-desktop', 'mod-story', { payload: '② 开通·拼装·发Job' }),
  e('story-c', 'mod-app', 'mod-story', { payload: '③ 取结果' }),
]
