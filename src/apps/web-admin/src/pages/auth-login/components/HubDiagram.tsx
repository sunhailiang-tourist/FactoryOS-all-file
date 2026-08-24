/**
 * 模块：src/apps/web-admin/src/pages/auth-login/components/HubDiagram.tsx
 * 作用：Ax OS 登录页右侧智能中枢拓扑图（1:1 复刻 Figma Make PageLogin）
 * 怎么用：AuthLoginPage 桌面布局右侧挂载
 * 解决：登录页视觉真源与 Make 一致
 * 上游：AI Manufacturing System Design App.tsx HubDiagram
 * 下游：AuthLoginPage
 * 关联：docs/设计/ax-os-ui/ax-os-login-v4-smart-hub.png
 */
import type { ReactNode } from "react";

function ScifiNode({ name, x, y }: { name: string; x: number; y: number }) {
  const icons: Record<string, ReactNode> = {

    // ERP: hub-and-spoke showing integrated business modules
    ERP: (
      <g>
        {/* Spoke lines with traveling data packets */}
        {([0,72,144,216,288] as number[]).map((a, i) => {
          const rad = a * Math.PI / 180;
          const x1 = Math.cos(rad)*18, y1 = Math.sin(rad)*18 - 14;
          const x2 = Math.cos(rad)*46, y2 = Math.sin(rad)*46 - 14;
          return (
            <g key={a}>
              <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#38bdf8" strokeWidth="1.3" opacity=".75"/>
              <circle r="2.8" fill="#88ffff" filter="url(#pGlow)" opacity=".9">
                <animateMotion path={`M${x1} ${y1} L${x2} ${y2}`}
                  dur={`${1.1+i*0.15}s`} repeatCount="indefinite" begin={`${-i*0.22}s`} calcMode="linear"/>
              </circle>
            </g>
          );
        })}
        {/* Central hub */}
        <circle cx="0" cy="-14" r="18" fill="#031840" stroke="#38d2ff" strokeWidth="1.8"/>
        <circle cx="0" cy="-14" r="11" fill="#0a4fa0" stroke="#60d8ff" strokeWidth="1.2">
          <animate attributeName="opacity" values=".55;1;.55" dur="2s" repeatCount="indefinite"/>
        </circle>
        {/* 5 department module nodes */}
        {([
          [0,   "FIN"],
          [72,  "HR"],
          [144, "SCM"],
          [216, "CRM"],
          [288, "MFG"],
        ] as [number,string][]).map(([a, lbl]) => {
          const rad = a * Math.PI / 180;
          const mx = Math.cos(rad)*46, my = Math.sin(rad)*46 - 14;
          return (
            <g key={a}>
              <rect x={mx-11} y={my-10} width="22" height="20" rx="3"
                fill="#021130" stroke="#1572c0" strokeWidth="1"/>
              <text x={mx} y={my+4} textAnchor="middle" fill="#5cc4ff"
                fontSize="7.5" fontWeight="700" fontFamily="Exo 2">{lbl}</text>
            </g>
          );
        })}
      </g>
    ),

    // MES: factory silhouette with gear and conveyor belt
    MES: (
      <g>
        {/* Factory body */}
        <rect x="-42" y="-10" width="84" height="42" rx="2" fill="#021130" stroke="#1572c0" strokeWidth="1"/>
        {/* Sawtooth factory roof (skylights) */}
        <path d="M-42,-10 L-28,-35 L-14,-10 L0,-35 L14,-10 L28,-35 L42,-10"
          fill="#031848" stroke="#38bdf8" strokeWidth="1.3"/>
        {/* Chimney */}
        <rect x="30" y="-68" width="14" height="60" rx="1.5" fill="#021130" stroke="#1572c0" strokeWidth="1"/>
        {/* Data stream from chimney */}
        <circle cx="37" cy="-72" r="6" fill="#38bdf8" opacity=".35">
          <animate attributeName="cy"      values="-72;-90;-72" dur="2.2s" repeatCount="indefinite"/>
          <animate attributeName="r"       values="5;12;5"      dur="2.2s" repeatCount="indefinite"/>
          <animate attributeName="opacity" values=".35;0;.35"   dur="2.2s" repeatCount="indefinite"/>
        </circle>
        {/* Large gear */}
        <circle cx="-10" cy="15" r="17" fill="#031848" stroke="#1572c0" strokeWidth="1"/>
        <circle cx="-10" cy="15" r="9" fill="#0a4080" stroke="#60d8ff" strokeWidth="1.3">
          <animateTransform attributeName="transform" type="rotate"
            from="0 -10 15" to="360 -10 15" dur="5s" repeatCount="indefinite"/>
        </circle>
        {([0,30,60,90,120,150,180,210,240,270,300,330] as number[]).map(ga => {
          const r = ga * Math.PI / 180;
          return (
            <line key={ga}
              x1={-10 + Math.cos(r)*17} y1={15 + Math.sin(r)*17}
              x2={-10 + Math.cos(r)*22} y2={15 + Math.sin(r)*22}
              stroke="#38d2ff" strokeWidth="3.5" strokeLinecap="round"/>
          );
        })}
        {/* Factory windows */}
        <rect x="-38" y="-8"  width="14" height="14" rx="1" fill="#041050" stroke="#1068b8" strokeWidth=".8"/>
        <rect x="-20" y="-8"  width="14" height="14" rx="1" fill="#041050" stroke="#1068b8" strokeWidth=".8"/>
        <line x1="-38" y1="-1" x2="-24" y2="-1" stroke="#38bdf8" strokeWidth=".5" opacity=".6"/>
        <line x1="-20" y1="-1" x2="-6"  y2="-1" stroke="#38bdf8" strokeWidth=".5" opacity=".6"/>
        {/* Conveyor belt */}
        <rect x="-42" y="30" width="84" height="6" rx="3" fill="#031848" stroke="#1572c0" strokeWidth=".8"/>
        {[0,1].map(i => (
          <rect key={i} y="29" width="14" height="8" rx="2" fill="#0a4080" stroke="#38bdf8" strokeWidth=".8">
            <animateMotion path="M-42,0 L42,0" dur="2s" repeatCount="indefinite" begin={`${-i*1}s`} calcMode="linear"/>
          </rect>
        ))}
      </g>
    ),

    // WMS: warehouse racking with stacked pallets
    WMS: (
      <g>
        {/* Vertical rack uprights */}
        <line x1="-46" y1="-65" x2="-46" y2="30" stroke="#1572c0" strokeWidth="4"/>
        <line x1="46"  y1="-65" x2="46"  y2="30" stroke="#1572c0" strokeWidth="4"/>
        <line x1="0"   y1="-65" x2="0"   y2="30" stroke="#0d5090" strokeWidth="2.5"/>
        {/* 3 shelf rails */}
        {([-60,-22,16] as number[]).map(sy => (
          <line key={sy} x1="-46" y1={sy} x2="46" y2={sy} stroke="#1e8fd6" strokeWidth="2.5"/>
        ))}
        {/* Top shelf: 4 small boxes */}
        {([-44,-22,0,22] as number[]).map(bx => (
          <rect key={bx} x={bx} y={-59} width="18" height="38" rx="2"
            fill="#031848" stroke="#38bdf8" strokeWidth=".9"/>
        ))}
        {/* Mid shelf: 3 taller boxes */}
        {([-44,-16,12] as number[]).map(bx => (
          <rect key={bx} x={bx} y={-21} width="22" height="38" rx="2"
            fill="#021130" stroke="#1572c0" strokeWidth=".9"/>
        ))}
        {/* Bottom shelf: 2 wide boxes */}
        <rect x="-44" y="17" width="38" height="12" rx="2" fill="#031848" stroke="#38bdf8" strokeWidth=".9"/>
        <rect x="6"   y="17" width="38" height="12" rx="2" fill="#021130" stroke="#1572c0" strokeWidth=".9"/>
        {/* Scanning beam */}
        <line x1="-44" x2="44" stroke="#38d2ff" strokeWidth="3" strokeLinecap="round" opacity=".85" y1="-60" y2="-60">
          <animate attributeName="y1" values="-60;28;-60" dur="2.4s" repeatCount="indefinite" calcMode="linear"/>
          <animate attributeName="y2" values="-60;28;-60" dur="2.4s" repeatCount="indefinite" calcMode="linear"/>
          <animate attributeName="opacity" values=".9;.2;.9" dur="2.4s" repeatCount="indefinite"/>
        </line>
        {/* LED status */}
        <circle cx="42" cy="-60" r="3" fill="#38d2ff">
          <animate attributeName="opacity" values=".4;1;.4" dur="1.6s" repeatCount="indefinite"/>
        </circle>
        <circle cx="42" cy="-22" r="3" fill="#38bdf8">
          <animate attributeName="opacity" values=".4;1;.4" dur="2.1s" repeatCount="indefinite" begin=".5s"/>
        </circle>
      </g>
    ),

    // PLM: 3D product cube with 4-stage lifecycle ring
    PLM: (
      <g>
        {/* Lifecycle ring (dashed, rotating) */}
        <circle cx="0" cy="-12" r="52" fill="none" stroke="#38bdf8" strokeWidth="1" strokeDasharray="6 12" opacity=".45">
          <animateTransform attributeName="transform" type="rotate"
            from="0 0 -12" to="360 0 -12" dur="14s" repeatCount="indefinite"/>
        </circle>
        {/* 4 lifecycle stage nodes */}
        {([
          {a:-90, lbl:"设计", col:"#38d2ff"},
          {a:0,   lbl:"制造", col:"#38bdf8"},
          {a:90,  lbl:"维护", col:"#1890d4"},
          {a:180, lbl:"退役", col:"#0d5090"},
        ] as {a:number;lbl:string;col:string}[]).map(({a, lbl, col}) => {
          const rad = a * Math.PI / 180;
          const nx = Math.cos(rad)*52, ny = Math.sin(rad)*52 - 12;
          const px = Math.cos(rad)*18, py = Math.sin(rad)*18 - 12;
          return (
            <g key={a}>
              <line x1={px} y1={py} x2={nx} y2={ny} stroke="#38bdf8" strokeWidth=".8" opacity=".5" strokeDasharray="3 5"/>
              <circle cx={nx} cy={ny} r="10" fill="#021130" stroke={col} strokeWidth="1.3"/>
              <text x={nx} y={ny+4} textAnchor="middle" fontSize="7" fill={col}
                fontWeight="700" fontFamily="Exo 2">{lbl}</text>
            </g>
          );
        })}
        {/* 3D isometric box at center */}
        {/* Front face */}
        <rect x="-18" y="-28" width="36" height="32" rx="1.5" fill="#021130" stroke="#38d2ff" strokeWidth="1.4"/>
        {/* Top face */}
        <path d="M-18,-28 L0,-40 L36,-40 L18,-28" fill="#031848" stroke="#38bdf8" strokeWidth="1.1"/>
        {/* Right face */}
        <path d="M18,-28 L36,-40 L36,4 L18,4" fill="#021740" stroke="#1572c0" strokeWidth="1"/>
        {/* Internal grid lines */}
        <line x1="-18" y1="-12" x2="18" y2="-12" stroke="#1572c0" strokeWidth=".7" opacity=".6"/>
        <line x1="0"   y1="-28" x2="0"  y2="4"   stroke="#1572c0" strokeWidth=".7" opacity=".6"/>
        {/* Top face lines */}
        <line x1="0" y1="-40" x2="18" y2="-28" stroke="#1572c0" strokeWidth=".6" opacity=".5"/>
      </g>
    ),

    // OA: office workflow — 3 connected people+document nodes
    OA: (
      <g>
        {/* Node A: top-left */}
        <g transform="translate(-32,-38)">
          <circle cx="0" cy="-18" r="9" fill="#031848" stroke="#38d2ff" strokeWidth="1.2"/>
          <path d="M-9,-10 Q0,-6 9,-10" fill="#031848" stroke="#38d2ff" strokeWidth="1"/>
          <rect x="-12" y="-4" width="24" height="26" rx="2.5" fill="#021130" stroke="#38d2ff" strokeWidth="1.2"/>
          <line x1="-8" y1="3"  x2="8"  y2="3"  stroke="#38bdf8" strokeWidth=".9"/>
          <line x1="-8" y1="9"  x2="8"  y2="9"  stroke="#38bdf8" strokeWidth=".9"/>
          <line x1="-8" y1="15" x2="2"  y2="15" stroke="#38bdf8" strokeWidth=".9"/>
        </g>
        {/* Node B: top-right */}
        <g transform="translate(32,-38)">
          <circle cx="0" cy="-18" r="9" fill="#031848" stroke="#38bdf8" strokeWidth="1.2"/>
          <path d="M-9,-10 Q0,-6 9,-10" fill="#031848" stroke="#38bdf8" strokeWidth="1"/>
          <rect x="-12" y="-4" width="24" height="26" rx="2.5" fill="#021130" stroke="#38bdf8" strokeWidth="1.2"/>
          <line x1="-8" y1="3"  x2="8"  y2="3"  stroke="#38bdf8" strokeWidth=".9"/>
          <line x1="-8" y1="9"  x2="8"  y2="9"  stroke="#38bdf8" strokeWidth=".9"/>
          <line x1="-8" y1="15" x2="2"  y2="15" stroke="#38bdf8" strokeWidth=".9"/>
        </g>
        {/* Node C: bottom-center */}
        <g transform="translate(0,16)">
          <circle cx="0" cy="-18" r="9" fill="#031848" stroke="#1572c0" strokeWidth="1.2"/>
          <path d="M-9,-10 Q0,-6 9,-10" fill="#031848" stroke="#1572c0" strokeWidth="1"/>
          <rect x="-12" y="-4" width="24" height="26" rx="2.5" fill="#021130" stroke="#1572c0" strokeWidth="1.2"/>
          <line x1="-8" y1="3"  x2="8"  y2="3"  stroke="#38bdf8" strokeWidth=".9"/>
          <line x1="-8" y1="9"  x2="8"  y2="9"  stroke="#38bdf8" strokeWidth=".9"/>
          {/* Checkmark = completed */}
          <path d="M-5,17 L-1,21 L7,13" fill="none" stroke="#38d2ff" strokeWidth="1.8" strokeLinecap="round"/>
        </g>
        {/* Connection A→B */}
        <line x1="-18,-38" x2="18,-38" stroke="#38bdf8" strokeWidth="1.3" strokeDasharray="3 5" opacity=".7" y1="-38" y2="-38"/>
        <circle r="3" fill="#88ffff" filter="url(#pGlow)" opacity=".9">
          <animateMotion path="M-18,-38 L18,-38" dur="1.4s" repeatCount="indefinite" calcMode="linear"/>
        </circle>
        {/* Connection B→C */}
        <line x1="20" y1="-20" x2="8" y2="-4" stroke="#38bdf8" strokeWidth="1.3" strokeDasharray="3 5" opacity=".7"/>
        <circle r="3" fill="#88ffff" filter="url(#pGlow)" opacity=".9">
          <animateMotion path="M20,-20 L8,-4" dur="1.3s" repeatCount="indefinite" begin="-0.4s" calcMode="linear"/>
        </circle>
        {/* Connection C→A */}
        <line x1="-8" y1="-4" x2="-20" y2="-20" stroke="#38bdf8" strokeWidth="1.3" strokeDasharray="3 5" opacity=".7"/>
        <circle r="3" fill="#88ffff" filter="url(#pGlow)" opacity=".9">
          <animateMotion path="M-8,-4 L-20,-20" dur="1.5s" repeatCount="indefinite" begin="-0.7s" calcMode="linear"/>
        </circle>
      </g>
    ),
  };

  return (
    <g transform={`translate(${x} ${y})`}>
      <ellipse cy="58" rx="72" ry="24" fill="#0284c7" opacity=".18" filter="url(#sBlur)">
        <animate attributeName="opacity" values=".12;.25;.12" dur="3.5s" repeatCount="indefinite"/>
      </ellipse>
      <ellipse cy="52" rx="54" ry="15" fill="#011628" stroke="#1e8fd6" strokeWidth="1.2"/>
      <ellipse cy="52" rx="42" ry="10" fill="none" stroke="#4dc8f5" strokeWidth=".85" opacity=".72"/>
      <ellipse cy="52" rx="60" ry="18" fill="none" stroke="#0a4a80" strokeWidth=".65" strokeDasharray="5 8" opacity=".45"/>
      {icons[name]}
      <text y="76" textAnchor="middle" fill="#cdf2ff" fontSize="22" fontWeight="700"
        letterSpacing=".6" fontFamily="Exo 2, sans-serif" filter="url(#tGlow)">{name}</text>
    </g>
  );
}

/**
 * 功能：登录页右侧 ERP/MES/WMS/PLM/OA 智能中枢 SVG。
 * 业务含义：Ax OS「全域连接」视觉真源；与 Make PageLogin 1:1。
 * 上游：AuthLoginPage 桌面布局。
 * 下游：无（纯展示）。
 */
export function HubDiagram() {
  const cx = 424, cy = 330;
  const nodes = [
    { name: "ERP", x: 423, y: 110 },
    { name: "MES", x: 800, y: 302 },
    { name: "WMS", x: 666, y: 525 },
    { name: "PLM", x: 190, y: 525 },
    { name: "OA",  x:  65, y: 327 },
  ] as const;

  // Circuit trace segments inside the intelligence sphere (local coords 0,0)
  const circuitTraces = [
    "M -60,-62 H -24 V -38 H 34",
    "M 58,-55 H 22 V -28 H -36",
    "M -85,0 H -48 V 18 H 80",
    "M -68,42 H -28 V 60 H 18",
    "M 62,50 H 28 V 34 H -18",
    "M 44,-72 V -32 H 72 V 2",
    "M -48,-70 V -46 H -76 V -16",
  ] as string[];

  const circuitNodes = [
    [-24,-62],[-24,-38],[34,-38],
    [22,-55],[22,-28],[-36,-28],
    [-48,0],[-48,18],[80,18],
    [-28,42],[-28,60],[18,60],
    [28,50],[28,34],[-18,34],
    [44,-32],[72,-32],[72,2],
    [-48,-46],[-76,-46],[-76,-16],
  ] as [number,number][];

  return (
    <svg viewBox="0 0 940 760" className="h-full w-full" aria-label="Ax OS intelligence hub" role="img">
      <defs>
        <radialGradient id="bgAura" cx="45%" cy="43%" r="56%">
          <stop offset="0"   stopColor="#0a2460" stopOpacity=".85"/>
          <stop offset=".55" stopColor="#041230" stopOpacity=".45"/>
          <stop offset="1"   stopColor="#00081a" stopOpacity="0"/>
        </radialGradient>
        <radialGradient id="sphereG" cx="32%" cy="24%" r="72%">
          <stop offset="0"   stopColor="#d4f6ff" stopOpacity=".92"/>
          <stop offset=".1"  stopColor="#52d0f2" stopOpacity=".88"/>
          <stop offset=".35" stopColor="#0a58b0" stopOpacity=".94"/>
          <stop offset=".7"  stopColor="#052660" stopOpacity=".97"/>
          <stop offset="1"   stopColor="#021035"/>
        </radialGradient>
        <radialGradient id="orbHalo" cx="50%" cy="50%" r="50%">
          <stop offset="0"  stopColor="#38bdf8" stopOpacity=".7"/>
          <stop offset=".6" stopColor="#0284c7" stopOpacity=".2"/>
          <stop offset="1"  stopColor="#0284c7" stopOpacity="0"/>
        </radialGradient>
        <radialGradient id="scanSweep" cx="0%" cy="50%" r="100%">
          <stop offset="0"  stopColor="#a0f0ff" stopOpacity="0"/>
          <stop offset=".6" stopColor="#40d8ff" stopOpacity=".1"/>
          <stop offset="1"  stopColor="#40d8ff" stopOpacity=".28"/>
        </radialGradient>
        <filter id="sBlur" x="-100%" y="-100%" width="300%" height="300%">
          <feGaussianBlur stdDeviation="16"/>
        </filter>
        <filter id="bBlur" x="-60%" y="-60%" width="220%" height="220%">
          <feGaussianBlur stdDeviation="5"/>
        </filter>
        <filter id="tGlow" x="-50%" y="-50%" width="200%" height="200%">
          <feGaussianBlur in="SourceGraphic" stdDeviation="2.5" result="b"/>
          <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
        </filter>
        <filter id="pGlow" x="-250%" y="-250%" width="600%" height="600%">
          <feGaussianBlur in="SourceGraphic" stdDeviation="4" result="b"/>
          <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
        </filter>
        <filter id="orbGF" x="-70%" y="-70%" width="240%" height="240%">
          <feGaussianBlur in="SourceGraphic" stdDeviation="22" result="b"/>
          <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
        </filter>
        <pattern id="hexBg" width="38" height="33" patternUnits="userSpaceOnUse">
          <path d="M9 1H28L36 16.5L28 32H9L1 16.5Z" fill="none" stroke="#09274e" strokeWidth=".65" opacity=".5"/>
        </pattern>
        <pattern id="dotG" width="22" height="22" patternUnits="userSpaceOnUse">
          <circle cx="11" cy="11" r=".9" fill="#071e40" opacity=".55"/>
        </pattern>
        <clipPath id="sphereClip" transform={`translate(${cx} ${cy})`}>
          <circle r="92"/>
        </clipPath>
      </defs>

      <ellipse cx={cx} cy={cy} rx="430" ry="285" fill="url(#bgAura)" opacity=".95"/>

      {/* ── Four-corner value-prop cards (rendered before orbit ring so ring passes over them) ── */}
      {([
        {
          cx: 18, cy: 16,   // top-left
          bracketX: 18, bracketY: 16, bDx: 1,  bDy: 1,
          label: "打破孤岛",   num: "01", accent: "#38d2ff", sub: "系统互联 · 数据畅通",
        },
        {
          cx: 727, cy: 16,  // top-right
          bracketX: 922, bracketY: 16, bDx: -1, bDy: 1,
          label: "执行可管",   num: "02", accent: "#4aaeff", sub: "流程闭环 · 实时管控",
        },
        {
          cx: 18, cy: 672,  // bottom-left
          bracketX: 18, bracketY: 744, bDx: 1,  bDy: -1,
          label: "决策可追",   num: "03", accent: "#2dd4bf", sub: "链路留痕 · 全程溯源",
        },
        {
          cx: 740, cy: 672, // bottom-right
          bracketX: 935, bracketY: 744, bDx: -1, bDy: -1,
          label: "AI 降复杂度", num: "04", accent: "#a78bfa", sub: "智能协同 · 降本提效",
        },
      ]).map(({ cx: cardX, cy: cardY, bracketX, bracketY, bDx, bDy, label, num, accent, sub }) => (
        <g key={label}>
          <g transform={`translate(${cardX} ${cardY})`}>
            <rect x="0" y="0" width="195" height="72" rx="8"
              fill="#030c1e" fillOpacity=".88"
              stroke={accent} strokeWidth=".75" strokeOpacity=".3"/>
            <rect x="0" y="8" width="4" height="56" rx="2" fill={accent} opacity=".9"/>
            <rect x="14" y="12" width="26" height="16" rx="3"
              fill={accent} fillOpacity=".1" stroke={accent} strokeWidth=".7" strokeOpacity=".5"/>
            <text x="27" y="24" textAnchor="middle" fill={accent}
              fontSize="10" fontWeight="700" fontFamily="Exo 2, sans-serif" letterSpacing=".5">{num}</text>
            <text x="48" y="30" fill="white" fontSize="18" fontWeight="800"
              fontFamily="Noto Sans SC, sans-serif">{label}</text>
            <text x="14" y="56" fill={accent} fontSize="10.5" opacity=".6"
              fontFamily="Noto Sans SC, sans-serif" letterSpacing=".8">{sub}</text>
          </g>
          <path
            d={`M${bracketX + bDx*18},${bracketY} L${bracketX},${bracketY} L${bracketX},${bracketY + bDy*18}`}
            fill="none" stroke={accent} strokeWidth="2" strokeLinecap="round" opacity=".7"/>
        </g>
      ))}

      {/* Outer orbit rings */}
      <ellipse cx={cx} cy={cy} rx="426" ry="268" fill="none" stroke="#063d6a" strokeWidth=".8" opacity=".38"/>
      <ellipse cx={cx} cy={cy} rx="410" ry="255" fill="none" stroke="#0a5a9a" strokeWidth=".5" opacity=".28"/>
      <ellipse cx={cx} cy={cy} rx="398" ry="247" fill="none" stroke="#1a90d4"
        strokeWidth="1.2" strokeDasharray="10 18" opacity=".6">
        <animateTransform attributeName="transform" type="rotate"
          from={`0 ${cx} ${cy}`} to={`360 ${cx} ${cy}`} dur="80s" repeatCount="indefinite"/>
      </ellipse>

      {/* Energy beams + bidirectional data packets */}
      {nodes.map((node, i) => {
        const dx = node.x - cx, dy = node.y - cy;
        const len = Math.hypot(dx, dy), nx = dx/len, ny = dy/len;
        const x1 = cx + nx*96,  y1 = cy + ny*96;
        const x2 = node.x - nx*64, y2 = node.y - ny*64;
        const pOut = `M${x1} ${y1} L${x2} ${y2}`;
        const pIn  = `M${x2} ${y2} L${x1} ${y1}`;
        const d1 = 1.9 + i*0.14, d2 = 2.6 + i*0.11;
        return (
          <g key={node.name}>
            <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#0ea5e9" strokeWidth="24" opacity=".07" filter="url(#bBlur)"/>
            <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#38bdf8" strokeWidth="6"  opacity=".2"/>
            <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#7ee8ff" strokeWidth="2"  opacity=".8"/>
            <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#f0fdff" strokeWidth=".8" opacity=".65"/>
            {([0, 0.38, 0.72] as number[]).map((off, di) => (
              <circle key={`o${di}`} r="5" fill="#88ffff" filter="url(#pGlow)" opacity=".95">
                <animateMotion dur={`${d1}s`} repeatCount="indefinite" begin={`${-off*d1}s`} path={pOut} calcMode="linear"/>
              </circle>
            ))}
            {([0.18, 0.56] as number[]).map((off, di) => (
              <circle key={`i${di}`} r="3.5" fill="#38bdf8" filter="url(#pGlow)" opacity=".7">
                <animateMotion dur={`${d2}s`} repeatCount="indefinite" begin={`${-off*d2}s`} path={pIn} calcMode="linear"/>
              </circle>
            ))}
          </g>
        );
      })}

      {/* ── Intelligence Sphere Center ── */}
      <g transform={`translate(${cx} ${cy})`}>
        {/* Ambient halo */}
        <circle r="210" fill="url(#orbHalo)" opacity=".45" filter="url(#orbGF)"/>

        {/* Pulsing rings */}
        <circle r="112" fill="none" stroke="#1890d4" strokeWidth=".8" opacity=".28">
          <animate attributeName="r"       values="108;118;108" dur="3s"   repeatCount="indefinite"/>
          <animate attributeName="opacity" values=".18;.42;.18" dur="3s"   repeatCount="indefinite"/>
        </circle>
        <circle r="100" fill="none" stroke="#38bdf8" strokeWidth=".7" opacity=".32">
          <animate attributeName="r"       values="97;105;97"   dur="2.4s" repeatCount="indefinite"/>
          <animate attributeName="opacity" values=".22;.46;.22" dur="2.4s" repeatCount="indefinite"/>
        </circle>

        {/* Rotating orbital rings */}
        <ellipse rx="96" ry="36" fill="none" stroke="#38d2ff" strokeWidth="1" opacity=".55">
          <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="12s" repeatCount="indefinite"/>
        </ellipse>
        <ellipse rx="96" ry="30" fill="none" stroke="#0ea5e9" strokeWidth=".75" opacity=".36">
          <animateTransform attributeName="transform" type="rotate" from="60" to="420" dur="18s" repeatCount="indefinite"/>
        </ellipse>
        <ellipse rx="96" ry="26" fill="none" stroke="#7dd3fc" strokeWidth=".55" opacity=".26">
          <animateTransform attributeName="transform" type="rotate" from="-42" to="-402" dur="22s" repeatCount="indefinite"/>
        </ellipse>

        {/* Circuit traces + nodes inside sphere (clipped) */}
        <g clipPath="url(#sphereClip)">
          {circuitTraces.map((d, i) => (
            <path key={i} d={d} fill="none" stroke="#38bdf8" strokeWidth="1.2" opacity=".38"/>
          ))}
          {circuitNodes.map(([nx2, ny2], i) => (
            <rect key={i} x={nx2-3} y={ny2-3} width="6" height="6" rx="1"
              fill="#60d8ff" opacity=".55"/>
          ))}
          {/* Animated data pulses along traces */}
          {([
            {path:"M -60,-62 H -24 V -38 H 34", dur:"2.2s", delay:"0s"},
            {path:"M 58,-55 H 22 V -28 H -36",  dur:"2s",   delay:"0.4s"},
            {path:"M -85,0 H -48 V 18 H 80",    dur:"2.4s", delay:"0.8s"},
            {path:"M -68,42 H -28 V 60 H 18",   dur:"2s",   delay:"0.2s"},
            {path:"M 44,-72 V -32 H 72 V 2",    dur:"1.8s", delay:"0.6s"},
          ] as {path:string;dur:string;delay:string}[]).map(({path,dur,delay},i) => (
            <circle key={i} r="3.5" fill="#a0ffff" opacity=".9" filter="url(#pGlow)">
              <animateMotion dur={dur} repeatCount="indefinite" begin={delay} path={path} calcMode="linear"/>
            </circle>
          ))}
          {/* Rotating scan sweep */}
          <path d="M 0,0 L 200,0 A 200 200 0 0 0 170,-105 Z" fill="url(#scanSweep)" opacity=".6">
            <animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="5s" repeatCount="indefinite"/>
          </path>
        </g>

        {/* Sphere surface */}
        <circle r="92" fill="url(#sphereG)" stroke="#60d8ff" strokeWidth="1.5"/>

        {/* Latitude lines (globe feel) */}
        {([-44,-22,0,22,44] as number[]).map(ry => {
          const rx2 = Math.sqrt(Math.max(0, 92*92 - ry*ry));
          return <ellipse key={ry} cx="0" cy={ry} rx={rx2*.97} ry={Math.abs(ry)*.3+5}
            fill="none" stroke="#90e4ff" strokeWidth=".5" opacity=".3"/>;
        })}
        {/* Longitude lines */}
        {([0,36,72,108,144] as number[]).map(a => (
          <ellipse key={a} rx="18" ry="92" fill="none" stroke="#60c8ff"
            strokeWidth=".45" opacity=".25" transform={`rotate(${a})`}/>
        ))}

        {/* Specular highlight */}
        <ellipse cx="-22" cy="-26" rx="24" ry="17" fill="white" opacity=".13"/>
        <ellipse cx="-14" cy="-20" rx="10" ry="7"  fill="white" opacity=".3"/>

        {/* Ax OS label */}
        <text y="9"  textAnchor="middle" fill="#f0fdff" fontSize="38" fontWeight="600"
          letterSpacing="1.5" fontFamily="Exo 2, sans-serif" filter="url(#tGlow)">Ax OS</text>
        <text y="27" textAnchor="middle" fill="#38d2ff" fontSize="9.5" fontWeight="700"
          letterSpacing="3.5" fontFamily="Exo 2, sans-serif" opacity=".85">DATA  HUB</text>
      </g>

      {/* Sci-fi nodes */}
      {nodes.map(node => <ScifiNode key={node.name} {...node}/>)}

    </svg>
  );
}
