import { useState } from 'react'
import type { Boxes as Draw, Figure } from '../link'
import { Step, WIDE, fit, ink, reach } from './ink'

type Spot = [x: number, y: number, wide: number, high: number]
const tones = () => ({ plain: [ink.raised, ink.words], now: [ink.light, ink.table], good: [ink.yours, ink.table], bad: [ink.theirs, ink.table] }) as const

/** Where the line from the middle of a box toward (dx, dy) leaves it. */
function edge([x, y, w, h]: Spot, dx: number, dy: number): [number, number] {
  const t = Math.min(dx ? w / 2 / Math.abs(dx) : Infinity, dy ? h / 2 / Math.abs(dy) : Infinity)
  return [x + w / 2 + dx * t, y + h / 2 + dy * t]
}

function twoLines(label: string, size: number, room: number): string[] {
  if (reach(label, size) <= room) return [label]
  const words = label.split(' ')
  let best = [label]
  let least = Infinity
  for (let i = 1; i < words.length; i++) {
    const pair = [words.slice(0, i).join(' '), words.slice(i).join(' ')]
    const longest = Math.max(...pair.map((p) => p.length))
    if (longest < least) [best, least] = [pair, longest]
  }
  return best
}

export function Boxes({ fig, still, open }: { fig: Figure; still: boolean; open: boolean }) {
  const draw = fig.draw as Draw
  const place = fig.extra as Record<string, Spot>
  const trace = draw.trace ?? []
  const [at, setAt] = useState(still ? -1 : 0)
  const bottom = Math.max(...Object.values(place).map(([, y, , h]) => y + h))
  const tall = bottom + (trace.length && !still ? 76 : 8)
  const here = trace[at]
  const name = (id: string) => (!open && draw.hide?.includes(id) ? 'hidden' : draw.rows.flat().find((b) => b.id === id)!.label)
  const before = trace[at - 1]

  return (
    <svg viewBox={`0 0 ${WIDE} ${tall}`} role="group" aria-label={draw.arrows.map((a) => `${name(a.from)} to ${name(a.to)}`).join(', ')}>
      {draw.arrows.map((a, i) => {
        const [from, to] = [place[a.from]!, place[a.to]!]
        let dx = to[0] + to[2] / 2 - from[0] - from[2] / 2
        let dy = to[1] + to[3] / 2 - from[1] - from[3] / 2
        const long = Math.hypot(dx, dy)
        dx /= long
        dy /= long
        const back = draw.arrows.some((b) => b.from === a.to && b.to === a.from)
        const shift = back ? 16 : 0
        const [x0, y0] = edge(from, dx, dy).map((v, k) => v + (k ? dx : -dy) * shift) as [number, number]
        const [x1, y1] = edge(to, -dx, -dy).map((v, k) => v + (k ? dx : -dy) * shift) as [number, number]
        const lit = before === a.from && here === a.to
        const color = lit ? ink.light : ink.line
        const [mx, my] = [(x0 + x1) / 2, (y0 + y1) / 2]
        const wide = a.label ? reach(a.label, 16) + 14 : 0
        const flat = Math.abs(dy) < 0.1
        return (
          <g key={i}>
            <line x1={x0 + dx * 4} y1={y0 + dy * 4} x2={x1 - dx * 14} y2={y1 - dy * 14} stroke={color} strokeWidth={lit ? 5 : 3} strokeDasharray={a.dashed ? '8 7' : undefined} />
            <path d={`M${x1 - dx * 4} ${y1 - dy * 4}l${-dx * 14 - dy * 8} ${-dy * 14 + dx * 8}l${dy * 16} ${-dx * 16}z`} fill={color} />
            {a.label && (
              <>
                <rect x={mx - wide / 2} y={my - 13 - (flat ? 18 : 0)} width={wide} height={26} rx={8} fill={ink.table} />
                <text x={mx} y={my + 5 - (flat ? 18 : 0)} textAnchor="middle" fontSize={16} fill={lit ? ink.light : ink.quiet}>
                  {a.label}
                </text>
              </>
            )}
          </g>
        )
      })}
      {draw.rows.flat().map((b) => {
        const [x, y, w, h] = place[b.id]!
        const big = h > 90 ? 23 : 19
        const secret = !open && !!draw.hide?.includes(b.id)
        const [fill, words] = tones()[b.id === here ? 'now' : (b.tone ?? 'plain')]
        const lines = secret ? ['?'] : twoLines(b.label, big - 1, w - 16)
        const size = secret ? 34 : Math.min(...lines.map((l) => fit(l, big, w - 16)))
        const note = secret ? undefined : b.note
        const first = y + h / 2 + size * 0.35 - ((lines.length - 1) * size * 1.15 + (note ? 18 : 0)) / 2
        return (
          <g key={b.id}>
            <rect x={x} y={y} width={w} height={h} rx={18} fill={secret ? 'none' : fill} stroke={secret ? ink.line : 'none'} strokeWidth={2} strokeDasharray={secret ? '6 5' : undefined} />
            {lines.map((line, i) => (
              <text key={i} x={x + w / 2} y={first + i * size * 1.15} textAnchor="middle" fontSize={size} fontWeight={700} fill={secret ? ink.light : words}>
                {line}
              </text>
            ))}
            {note && (
              <text x={x + w / 2} y={first + (lines.length - 1) * size * 1.15 + 20} textAnchor="middle" fontSize={fit(note, 15, w - 14)} fill={words}>
                {note}
              </text>
            )}
          </g>
        )
      })}
      {trace.length > 0 && !still && (
        <>
          <text x={0} y={bottom + 50} fontSize={16} fill={ink.quiet}>
            Step {at + 1} of {trace.length}
          </text>
          <Step y={bottom + 22} name={at === trace.length - 1 ? 'Start again' : 'Next step'} act={() => setAt((at + 1) % trace.length)} />
        </>
      )}
    </svg>
  )
}
