/** 模块图注册表 */
import type { ModuleId } from '../shared/contracts/ports'
import type { E, N } from '../shared/graphKit'
import { adminEdges, adminNodes } from './admin/graph'
import { agentsEdges, agentsNodes } from './agents/graph'
import { appEdges, appNodes } from './app/graph'
import { desktopEdges, desktopNodes } from './desktop/graph'
import { integrateEdges, integrateNodes } from './integrate/graph'

export const MODULE_GRAPHS: Record<
  Exclude<ModuleId, never>,
  { nodes: N[]; edges: E[] }
> = {
  agents: { nodes: agentsNodes, edges: agentsEdges },
  admin: { nodes: adminNodes, edges: adminEdges },
  desktop: { nodes: desktopNodes, edges: desktopEdges },
  app: { nodes: appNodes, edges: appEdges },
  integrate: { nodes: integrateNodes, edges: integrateEdges },
}
