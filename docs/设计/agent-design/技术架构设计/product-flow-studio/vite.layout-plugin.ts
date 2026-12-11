/**
 * Vite 插件：宏观图谱布局落盘 + 自动备份 + 黄金副本
 *
 * GET  /__layout/macro         → data/macro-layout.json
 * GET  /__layout/macro/golden  → data/macro-layout.golden.json
 * PUT  /__layout/macro         → 先备份再写入 live
 * PUT  /__layout/macro/golden  → 显式钉黄金（需带 body）
 */
import fs from 'node:fs'
import path from 'node:path'
import type { Plugin } from 'vite'

const LIVE = 'data/macro-layout.json'
const GOLDEN = 'data/macro-layout.golden.json'
const BACKUP_DIR = 'data/backups'
const MAX_BACKUPS = 30

type LayoutBody = {
  edges?: Record<string, unknown>
  nodes?: Record<string, unknown>
  schema?: number
  updatedAt?: string
  nodeOrder?: string[]
  generation?: number
  pinned?: boolean
  pinNote?: string
  /** 仅 PUT golden 时：覆盖已钉黄金必须显式 true */
  confirmPin?: boolean
}

function edgeCount(body: LayoutBody | null | undefined): number {
  return body?.edges ? Object.keys(body.edges).length : 0
}

function readJson(filePath: string): LayoutBody | null {
  try {
    if (!fs.existsSync(filePath)) return null
    return JSON.parse(fs.readFileSync(filePath, 'utf8')) as LayoutBody
  } catch {
    return null
  }
}

function stampName(): string {
  const d = new Date()
  const p = (n: number) => String(n).padStart(2, '0')
  return `macro-layout-${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}-${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}.json`
}

function backupBeforeWrite(root: string, livePath: string) {
  if (!fs.existsSync(livePath)) return
  const dir = path.join(root, BACKUP_DIR)
  fs.mkdirSync(dir, { recursive: true })
  const dest = path.join(dir, stampName())
  fs.copyFileSync(livePath, dest)
  const files = fs
    .readdirSync(dir)
    .filter((f) => f.startsWith('macro-layout-') && f.endsWith('.json'))
    // 永久钉版备份：文件名含 pin / user-manual / golden 的永不轮转删除
    .filter((f) => !/-pin-|-user-manual|-golden/i.test(f))
    .sort()
  while (files.length > MAX_BACKUPS) {
    const old = files.shift()
    if (old) fs.unlinkSync(path.join(dir, old))
  }
}

export function macroLayoutPersistPlugin(): Plugin {
  let root = process.cwd()

  return {
    name: 'macro-layout-persist',
    configResolved(cfg) {
      root = cfg.root
    },
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        if (!req.url?.startsWith('/__layout/macro')) {
          next()
          return
        }

        const livePath = path.join(root, LIVE)
        const goldenPath = path.join(root, GOLDEN)
        const isGolden = req.url.startsWith('/__layout/macro/golden')

        if (req.method === 'GET') {
          try {
            const filePath = isGolden ? goldenPath : livePath
            // 黄金缺失时回落 live
            const target =
              fs.existsSync(filePath) ? filePath : livePath
            if (!fs.existsSync(target)) {
              res.statusCode = 404
              res.end('null')
              return
            }
            res.setHeader('Content-Type', 'application/json')
            res.end(fs.readFileSync(target, 'utf8'))
          } catch (e) {
            res.statusCode = 500
            res.end(String(e))
          }
          return
        }

        if (req.method === 'PUT') {
          const chunks: Buffer[] = []
          req.on('data', (c: Buffer) => chunks.push(c))
          req.on('end', () => {
            try {
              const incoming = JSON.parse(
                Buffer.concat(chunks).toString('utf8'),
              ) as LayoutBody
              const incomingEdgeCount = edgeCount(incoming)

              const targetPath = isGolden ? goldenPath : livePath
              const prev = readJson(targetPath)
              const existingGolden = readJson(goldenPath)

              // 黄金写入：一律要求 confirmPin（不依赖 pinned 字段，防丢）
              if (isGolden && incoming.confirmPin !== true) {
                res.statusCode = 409
                res.end('golden write requires confirmPin:true')
                return
              }

              // 禁止空 edges 覆盖已有关联
              if (incomingEdgeCount === 0 && prev && edgeCount(prev) > 0) {
                incoming.edges = prev.edges
              }

              // 禁止空 nodes 覆盖
              const inNodeCount = incoming.nodes
                ? Object.keys(incoming.nodes).length
                : 0
              const prevNodeCount = prev?.nodes
                ? Object.keys(prev.nodes).length
                : 0
              if (inNodeCount === 0 && prevNodeCount > 0) {
                res.statusCode = 400
                res.end('refuse empty nodes overwrite')
                return
              }
              // 黄金：禁止节点数变少（防误写半截）
              if (
                isGolden &&
                existingGolden?.nodes &&
                inNodeCount < Object.keys(existingGolden.nodes).length
              ) {
                res.statusCode = 400
                res.end('refuse golden node-count shrink')
                return
              }
              // live：禁止节点数低于已钉黄金（防浏览器脏内存回写冲掉用户版）
              if (
                !isGolden &&
                existingGolden?.nodes &&
                inNodeCount < Object.keys(existingGolden.nodes).length
              ) {
                res.statusCode = 409
                res.end(
                  'refuse live shrink below golden — reload page from disk',
                )
                return
              }

              fs.mkdirSync(path.dirname(targetPath), { recursive: true })
              if (isGolden && fs.existsSync(goldenPath)) {
                backupBeforeWrite(root, goldenPath)
              } else if (!isGolden) {
                backupBeforeWrite(root, livePath)
              }

              const { confirmPin: _confirmPin, ...toWrite } = incoming
              void _confirmPin
              fs.writeFileSync(targetPath, JSON.stringify(toWrite), 'utf8')

              // 仅首次无黄金时复制 live；已有钉版绝不自动覆盖
              if (!isGolden && !fs.existsSync(goldenPath)) {
                fs.copyFileSync(livePath, goldenPath)
              }

              res.setHeader('Content-Type', 'application/json')
              res.end(
                JSON.stringify({
                  ok: true,
                  edges: Object.keys(toWrite.edges ?? {}).length,
                  nodes: Object.keys(toWrite.nodes ?? {}).length,
                  golden: isGolden,
                }),
              )
            } catch (e) {
              res.statusCode = 400
              res.end(String(e))
            }
          })
          return
        }

        res.statusCode = 405
        res.end('Method Not Allowed')
      })
    },
  }
}
