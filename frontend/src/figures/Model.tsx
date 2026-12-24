import { useMemo, useRef, useState, type KeyboardEvent, type PointerEvent } from 'react'
import type { Figure, ModelDraw, Solid } from '../link'
import { WIDE, fit, ink, reach } from './ink'

type V = readonly [number, number, number]
type Poly = { at: V[]; part: number; hangs?: boolean; cut?: boolean }
type Node = { n: V; d: number; here: Poly[]; front?: Node; back?: Node }

const TALL = 470
const MID = [WIDE / 2, TALL / 2] as const
const dot = (a: V, b: V) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
const minus = (a: V, b: V): V => [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
const plus = (a: V, b: V, t = 1): V => [a[0] + b[0] * t, a[1] + b[1] * t, a[2] + b[2] * t]

function facing(at: V[]): V {
  let [x, y, z] = [0, 0, 0]
  at.forEach((a, i) => {
    const b = at[(i + 1) % at.length]!
    x += (a[1] - b[1]) * (a[2] + b[2])
    y += (a[2] - b[2]) * (a[0] + b[0])
    z += (a[0] - b[0]) * (a[1] + b[1])
  })
  const long = Math.hypot(x, y, z) || 1
  return [x / long, y / long, z / long]
}

/** Splits a face by a plane into what is behind it and what is in front. */
function split(at: V[], n: V, d: number, slack: number): [V[], V[]] {
  const far = at.map((p) => dot(p, n) - d)
  const back: V[] = []
  const front: V[] = []
  at.forEach((p, i) => {
    const q = at[(i + 1) % at.length]!
    const [a, b] = [far[i]!, far[(i + 1) % at.length]!]
    if (a <= slack) back.push(p)
    if (a >= -slack) front.push(p)
    if ((a < -slack && b > slack) || (a > slack && b < -slack)) {
      const mid = plus(p, minus(q, p), a / (a - b))
      back.push(mid)
      front.push(mid)
    }
  })
  return [back, front]
}

/** Sorts faces so that any view can draw them back to front, cutting the few that would overlap both ways. */
function tree(polys: Poly[], slack: number): Node | undefined {
  const [first, ...rest] = polys
  if (!first) return
  const n = facing(first.at)
  const d = dot(first.at[0]!, n)
  const node: Node = { n, d, here: [first] }
  const front: Poly[] = []
  const back: Poly[] = []
  for (const p of rest) {
    const far = p.at.map((v) => dot(v, n) - d)
    const ahead = far.some((f) => f > slack)
    const behind = far.some((f) => f < -slack)
    if (ahead && behind) {
      const [b, f] = split(p.at, n, d, slack)
      if (b.length > 2) back.push({ ...p, at: b })
      if (f.length > 2) front.push({ ...p, at: f })
    } else if (ahead) front.push(p)
    else if (behind) back.push(p)
    else node.here.push(p)
  }
  node.front = tree(front, slack)
  node.back = tree(back, slack)
  return node
}

function ordered(node: Node | undefined, eye: V, out: Poly[] = []): Poly[] {
  if (!node) return out
  const near = dot(node.n, eye) > 0
  ordered(near ? node.back : node.front, eye, out)
  out.push(...node.here)
  return ordered(near ? node.front : node.back, eye, out)
}

/** The model as printed up to a height, with the fresh cut closed over. */
function printed(faces: Solid['faces'], upTo: number, slack: number): Poly[] {
  const out: Poly[] = []
  const cuts = new Map<string, { part: number; rim: V[] }>()
  for (const f of faces) {
    const [below] = split(f.at, [0, 0, 1], upTo, slack)
    if (below.length < 3 || f.at.every((p) => p[2] >= upTo - slack && facing(f.at)[2] < 0)) continue
    if (!f.hidden) out.push({ at: below, part: f.part, hangs: f.hangs })
    if (f.at.some((p) => p[2] > upTo + slack)) {
      const key = `${f.part},${f.piece}`
      const cut = cuts.get(key) ?? { part: f.part, rim: [] }
      cut.rim.push(...below.filter((p) => Math.abs(p[2] - upTo) <= slack * 2))
      cuts.set(key, cut)
    }
  }
  for (const { part, rim } of cuts.values()) {
    if (rim.length < 3) continue
    const [cx, cy] = [0, 1].map((k) => rim.reduce((s, p) => s + p[k]!, 0) / rim.length) as [number, number]
    const round = [...rim].sort((a, b) => Math.atan2(a[1] - cy, a[0] - cx) - Math.atan2(b[1] - cy, b[0] - cx))
    out.push({ at: round.filter((p, i) => Math.hypot(...minus(p, round.at(i - 1)!)) > slack), part, cut: true })
  }
  return out.filter((p) => p.at.length > 2)
}

type Spot = readonly [number, number]
/** Is a spot under this shape? A sliver covers nothing worth counting. */
function covers(shape: Spot[], [x, y]: Spot): boolean {
  const next = (i: number) => shape[(i + 1) % shape.length]!
  const area = shape.reduce((sum, [ax, ay], i) => sum + ax * next(i)[1] - next(i)[0] * ay, 0) / 2
  return (
    Math.abs(area) > 1 &&
    shape.every(([ax, ay], i) => {
      const [bx, by] = next(i)
      return (bx - ax) * (y - ay) - (by - ay) * (x - ax) <= 0.5 * Math.hypot(bx - ax, by - ay)
    })
  )
}

function shade(hex: string, by: number): string {
  const to = by < 0 ? 0 : 255
  const parts = [1, 3, 5].map((i) => Math.round(parseInt(hex.slice(i, i + 2), 16) * (1 - Math.abs(by)) + to * Math.abs(by)))
  return `#${parts.map((v) => v.toString(16).padStart(2, '0')).join('')}`
}

export function Model({ fig, still, open }: { fig: Figure; still: boolean; open: boolean }) {
  const { parts, unit = 'mm', layers, overhang, turn = [30, 25], hide = [] } = fig.draw as ModelDraw
  const solid = fig.extra as Solid
  const [view, setView] = useState(turn)
  const [apart, setApart] = useState(0)
  const { low, high } = solid
  const tall = high[2] - low[2]
  const count = layers ? Math.ceil(tall / layers - 1e-6) : 0
  const [layer, setLayer] = useState(count)
  const held = useRef<[number, number] | undefined>(undefined)
  const size = Math.hypot(...minus(high, low))
  const slack = size * 1e-6
  const comesApart = parts.some((p) => p.apart)

  const sorted = useMemo(() => {
    const cut = layers && layer < count ? low[2] + layer * layers : Infinity
    const polys = printed(solid.faces, cut, slack).map((p) => ({ ...p, at: p.at.map((v) => plus(v, parts[p.part]!.apart ?? [0, 0, 0], apart)) }))
    // Large faces first make a flatter tree, and so fewer cuts.
    const spread = (p: Poly) => Math.max(...p.at.map((v) => Math.hypot(...minus(v, p.at[0]!))))
    return tree(polys.sort((a, b) => spread(b) - spread(a)), slack)
  }, [solid, layer, apart])

  const [a, b] = view.map((v) => (v! * Math.PI) / 180) as [number, number]
  const eye: V = [Math.sin(a) * Math.cos(b), -Math.cos(a) * Math.cos(b), Math.sin(b)]
  const right: V = [Math.cos(a), Math.sin(a), 0]
  const up: V = [-Math.sin(a) * Math.sin(b), Math.cos(a) * Math.sin(b), Math.cos(b)]
  const lamp: V = plus(plus(eye, up, 0.9), right, -0.7)
  const lit = Math.hypot(...lamp)

  // Room for the model from any side, so nothing jumps while it turns.
  const every = solid.faces.flatMap((f) => f.at.map((v) => plus(v, parts[f.part]!.apart ?? [0, 0, 0], apart)))
  const from = [0, 1, 2].map((k) => Math.min(...every.map((v) => v[k]!))) as unknown as V
  const to = [0, 1, 2].map((k) => Math.max(...every.map((v) => v[k]!))) as unknown as V
  const middle = plus(from, minus(to, from), 0.5)
  const zoom = (TALL - 16) / Math.hypot(...minus(to, from))
  const flat = (v: V) => {
    const w = minus(v, middle)
    return [MID[0] + dot(w, right) * zoom, MID[1] - dot(w, up) * zoom] as const
  }

  const tones = { plain: ink.spent, now: ink.light, good: ink.yours, bad: ink.theirs }
  const faces = ordered(sorted, eye).filter((p) => dot(facing(p.at), eye) > 1e-4)

  const shapes = faces.map((p) => p.at.map(flat))
  const secret = (name: string) => !open && hide.includes(name)
  const labels = parts.flatMap((p, i) => {
    const spots = shapes.flatMap((s, k) => (faces[k]!.part === i ? s : []))
    if (!spots.length) return []
    const center = [0, 1].map((k) => (Math.min(...spots.map((s) => s[k]!)) + Math.max(...spots.map((s) => s[k]!))) / 2) as [number, number]
    // Point at somewhere on the part that can be seen: nothing drawn after it may lie over the spot.
    let at = center
    let near = Infinity
    shapes.forEach((shape, k) => {
      if (faces[k]!.part !== i) return
      const mid = [0, 1].map((c) => shape.reduce((s, v) => s + v[c]!, 0) / shape.length) as [number, number]
      for (const s of [mid, ...shape.map((v) => [mid[0] + (v[0] - mid[0]) * 0.7, mid[1] + (v[1] - mid[1]) * 0.7] as [number, number])]) {
        const far = Math.hypot(s[0] - center[0], s[1] - center[1])
        if (far < near && !shapes.some((other, j) => j > k && faces[j]!.part !== i && covers(other, s))) [at, near] = [s, far]
      }
    })
    return [{ name: secret(p.name) ? '?' : p.name, at }]
  })
  const [left, other] = [[], []] as [typeof labels, typeof labels]
  labels.sort((p, q) => p.at[0] - q.at[0]).forEach((l, i) => (i < labels.length / 2 ? left : other).push(l))
  const placed = [left, other].flatMap((side, s) => {
    side.sort((p, q) => p.at[1] - q.at[1])
    let y = 0
    const ys = side.map((l) => (y = Math.max(l.at[1], y + 28, 20)))
    const over = Math.max(0, (ys.at(-1) ?? 0) - (TALL - 12))
    return side.map((l, i) => ({ ...l, x: s ? WIDE - 4 : 4, y: ys[i]! - over, end: !!s, wide: Math.min(112, reach(l.name, 17)) + 8 }))
  })

  const spin = (x: number, y: number) => setView(([r, t]) => [r + x, Math.max(-89, Math.min(89, t + y))])
  const onKey = (e: KeyboardEvent) => {
    const by = { ArrowLeft: [-10, 0], ArrowRight: [10, 0], ArrowUp: [0, 10], ArrowDown: [0, -10] }[e.key]
    if (!by) return
    e.preventDefault()
    spin(by[0]!, by[1]!)
  }
  const drag = (e: PointerEvent) => {
    if (!held.current) return
    spin((held.current[0] - e.clientX) * 0.5, (e.clientY - held.current[1]) * 0.5)
    held.current = [e.clientX, e.clientY]
  }
  const play = still
    ? {}
    : {
        tabIndex: 0,
        role: 'application',
        className: 'turns',
        onKeyDown: onKey,
        onPointerDown: (e: PointerEvent) => {
          e.currentTarget.setPointerCapture(e.pointerId)
          held.current = [e.clientX, e.clientY]
        },
        onPointerMove: drag,
        onPointerUp: () => (held.current = undefined),
        onPointerCancel: () => (held.current = undefined),
      }
  const hanging = overhang !== undefined && solid.faces.some((f) => f.hangs)
  const across = minus(high, low).map((v) => +v.toFixed(2)).join(' × ')

  return (
    <>
      <svg viewBox={`0 0 ${WIDE} ${TALL + 34}`} preserveAspectRatio="xMinYMin" {...play} aria-label={`Model of ${parts.map((p) => (secret(p.name) ? 'a hidden part' : p.name)).join(', ')}.${still ? '' : ' Turn it with the arrow keys'}`}>
        <rect width={WIDE} height={TALL} fill={ink.table} />
        {faces.map((p, i) => {
          const glow = dot(facing(p.at), lamp) / lit
          const base = p.hangs ? ink.theirs : p.cut ? ink.light : tones[parts[p.part]!.tone ?? 'plain']
          const fill = shade(base, p.cut ? 0 : p.hangs ? glow * 0.2 - 0.08 : glow * 0.55 - 0.42)
          return <path key={i} d={`M${p.at.map((v) => flat(v).map((c) => c.toFixed(1)).join(' ')).join('L')}z`} fill={fill} stroke={fill} strokeWidth={0.8} strokeLinejoin="round" />
        })}
        {placed.map((l, i) => (
          <g key={i}>
            <path d={`M${l.end ? l.x - l.wide : l.x + l.wide} ${l.y - 5}L${l.at[0].toFixed(1)} ${l.at[1].toFixed(1)}`} stroke={ink.table} strokeWidth={5} />
            <path d={`M${l.end ? l.x - l.wide : l.x + l.wide} ${l.y - 5}L${l.at[0].toFixed(1)} ${l.at[1].toFixed(1)}`} stroke={ink.words} strokeWidth={1.6} />
            <circle cx={l.at[0]} cy={l.at[1]} r={4} fill={ink.words} stroke={ink.table} strokeWidth={2} />
            <text x={l.x} y={l.y} textAnchor={l.end ? 'end' : 'start'} fontSize={fit(l.name, 17, 112)} fontWeight={600} fill={l.name === '?' ? ink.light : ink.words}>
              {l.name}
            </text>
          </g>
        ))}
        <text x={0} y={TALL + 26} fontSize={16} fill={ink.quiet}>
          {across} {unit}
        </text>
        {hanging && (
          <>
            <rect x={WIDE - 190} y={TALL + 12} width={16} height={16} rx={4} fill={ink.theirs} />
            <text x={WIDE} y={TALL + 26} textAnchor="end" fontSize={16} fill={ink.quiet}>
              Needs support under it
            </text>
          </>
        )}
      </svg>
      {!still && (
        <div className="controls">
          {!!layers && (
            <label>
              <span>
                Layer {layer} of {count}
              </span>
              <input type="range" min={1} max={count} value={layer} aria-label="Layers printed" onChange={(e) => setLayer(+e.target.value)} />
            </label>
          )}
          {comesApart && (
            <button type="button" onClick={() => setApart(apart ? 0 : 1)}>
              {apart ? 'Put it together' : 'Take it apart'}
            </button>
          )}
          <small>Drag to turn it.</small>
        </div>
      )}
    </>
  )
}
