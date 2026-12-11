/**
 * 自由拖拽 + 自由连线画布（React Flow）
 * 业务：系统设计节点关系演示；上游：App 舞台；下游：节点/边渲染
 */
import {
  Background,
  Controls,
  MiniMap,
  ReactFlow,
  addEdge,
  useEdgesState,
  useNodesState,
  type Connection,
  type Edge,
  type Node,
} from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { useCallback, type CSSProperties } from 'react'

const initialNodes: Node[] = [
  {
    id: 'idea',
    position: { x: 80, y: 120 },
    data: { label: '设计思路' },
    style: nodeStyle(),
  },
  {
    id: 'arch',
    position: { x: 360, y: 80 },
    data: { label: '架构模块' },
    style: nodeStyle(),
  },
  {
    id: 'ship',
    position: { x: 360, y: 200 },
    data: { label: '落地进度' },
    style: nodeStyle(),
  },
]

const initialEdges: Edge[] = [
  {
    id: 'e1',
    source: 'idea',
    target: 'arch',
    animated: true,
    style: { stroke: '#3d9cf0' },
  },
  {
    id: 'e2',
    source: 'idea',
    target: 'ship',
    animated: true,
    style: { stroke: '#3ecf8e' },
  },
]

function nodeStyle(): CSSProperties {
  return {
    background: '#1a222e',
    color: '#e8eef6',
    border: '1px solid rgba(255,255,255,0.12)',
    borderRadius: 12,
    padding: '10px 16px',
    fontSize: 13,
    fontWeight: 500,
  }
}

export function FlowCanvas() {
  const [nodes, , onNodesChange] = useNodesState(initialNodes)
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges)

  const onConnect = useCallback(
    (connection: Connection) =>
      setEdges((eds) =>
        addEdge(
          { ...connection, animated: true, style: { stroke: '#3d9cf0' } },
          eds,
        ),
      ),
    [setEdges],
  )

  return (
    <div className="panel-canvas">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        fitView
        proOptions={{ hideAttribution: true }}
      >
        <Background gap={22} size={1} color="rgba(255,255,255,0.05)" />
        <Controls />
        <MiniMap
          pannable
          zoomable
          maskColor="rgba(12,15,20,0.7)"
          nodeColor="#3d9cf0"
        />
      </ReactFlow>
    </div>
  )
}
