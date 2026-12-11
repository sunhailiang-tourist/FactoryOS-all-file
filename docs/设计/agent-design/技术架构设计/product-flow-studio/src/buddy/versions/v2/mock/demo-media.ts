/**
 * 多模态 Mock 媒体 — 会话种子与 sendImage 共用
 */
export type ImageSceneId = 'receipt' | 'board' | 'goods' | 'idcard' | 'whiteboard'

const SCENE_LABEL: Record<ImageSceneId, string> = {
  receipt: '单据/发票',
  board: '产线看板',
  goods: '实物/货箱',
  idcard: '工牌/人员',
  whiteboard: '白板备忘',
}

export function mockImageDataUrl(scene: ImageSceneId): string {
  const label = SCENE_LABEL[scene]
  const bg =
    scene === 'receipt'
      ? '#e8f2ef'
      : scene === 'board'
        ? '#1a2228'
        : scene === 'goods'
          ? '#dfe8e4'
          : scene === 'idcard'
            ? '#eef1f4'
            : '#f4efe6'
  const fg = scene === 'board' ? '#9ad9c4' : '#1a5c4c'
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="480" height="320">
    <rect width="100%" height="100%" fill="${bg}"/>
    <rect x="24" y="24" width="432" height="272" rx="16" fill="none" stroke="${fg}" stroke-width="2" stroke-dasharray="8 6" opacity="0.45"/>
    <text x="240" y="140" text-anchor="middle" font-family="system-ui,sans-serif" font-size="22" fill="${fg}" font-weight="600">${label}</text>
    <text x="240" y="178" text-anchor="middle" font-family="system-ui,sans-serif" font-size="13" fill="${fg}" opacity="0.75">Mock 拍照</text>
  </svg>`
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`
}

export function mockVideoPosterDataUrl() {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="480" height="320">
    <rect width="100%" height="100%" fill="#1a2228"/>
    <circle cx="240" cy="150" r="36" fill="#2d9a7f"/>
    <polygon points="232,134 232,166 258,150" fill="#fff"/>
    <text x="240" y="214" text-anchor="middle" font-family="system-ui,sans-serif" font-size="16" fill="#9ad9c4">现场短视频 · Mock 00:12</text>
  </svg>`
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`
}
