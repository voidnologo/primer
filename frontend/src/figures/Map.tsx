import { useState, type KeyboardEvent } from 'react'
import type { Figure, MapDraw } from '../link'
import { WIDE, fit, ink } from './ink'

const seen = {
  o: { word: 'clear', color: ink.light, dash: undefined },
  c: { word: 'in cover', color: ink.yours, dash: '10 7' },
  x: { word: 'blocked', color: ink.spent, dash: '2 7' },
} as const
type Seen = keyof typeof seen
const moves: Record<string, [number, number]> = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] }

/** One letter for a counter, with the number too when names differ only by that: R1, R2. */
function initials(name: string, all: string[]): string {
  const number = name.match(/\d+$/)?.[0]
  return name[0]! + (number && all.some((n) => n !== name && n[0] === name[0]) ? number : '')
}

export function Map({ fig, still, open }: { fig: Figure; still: boolean; open: boolean }) {
  const { grid, people, zones = [], sight, hide = [], sides } = fig.draw as MapDraw
  const views = (fig.extra ?? {}) as Record<string, string>
  const watcher = people.find((p) => p.name === sight)
  const [at, setAt] = useState(watcher?.at ?? [-1, -1])
  const cols = grid[0]!.length
  const size = Math.min(WIDE / cols, 520 / grid.length)
  const left = (WIDE - size * cols) / 2
  const high = size * grid.length
  const mid = ([x, y]: readonly number[]) => [left + (x! + 0.5) * size, (y! + 0.5) * size] as const
  const spot = (name: string, was: readonly number[]) => (name === sight ? at : was)
  const taken = ([x, y]: readonly number[]) => people.some((p) => p.name !== sight && p.at[0] === x && p.at[1] === y)
  const view = views[at.join()] ?? ''
  const secret = (name: string) => !open && hide.includes(name)
  const go = (to: [number, number]) => views[to.join()] !== undefined && !taken(to) && setAt(to)
  const onKey = (e: KeyboardEvent) => {
    const by = moves[e.key]
    if (!by) return
    e.preventDefault()
    go([at[0]! + by[0], at[1]! + by[1]])
  }
  const play = watcher && !still
  const told = people.flatMap((p, i) => (p.name === sight || !view ? [] : [{ name: p.name, how: secret(p.name) ? undefined : (view[i] as Seen) }]))
  const rows = Math.ceil(told.length / 3)
  const key = [['c', 'Low cover'], ['~', 'Slow ground']].filter(([mark]) => grid.some((row) => row.includes(mark!)))
  const keyY = high + (watcher ? 52 + rows * 28 : sides ? 40 : 0)

  return (
    <svg
      viewBox={`0 0 ${WIDE} ${keyY + (key.length ? 34 : 8)}`}
      preserveAspectRatio="xMinYMin"
      role="group"
      aria-label={`Map. ${fig.table.slice(1).map((r) => `${r[0]}${r[1] ? ` in ${r[1]}` : ''}`).join(', ')}`}
    >
      {grid.flatMap((row, y) =>
        [...row].map((cell, x) => {
          const [px, py] = [left + x * size, y * size]
          if (cell === ' ') return null
          return (
            <g key={`${x},${y}`} onClick={play ? () => go([x, y]) : undefined} className={play && cell !== '#' && cell !== 'c' ? 'press' : undefined}>
              <rect x={px + 1} y={py + 1} width={size - 2} height={size - 2} rx={size * 0.08} fill={cell === '#' ? ink.line : ink.room} />
              {cell === 'c' && <rect x={px + size * 0.16} y={py + size * 0.16} width={size * 0.68} height={size * 0.68} rx={size * 0.14} fill={ink.dimLight} />}
              {cell === '~' &&
                [0.25, 0.5, 0.75].map((k) => (
                  <path key={k} d={`M${px + size * 0.2} ${py + size * k}q${size * 0.15} ${-size * 0.12} ${size * 0.3} 0t${size * 0.3} 0`} fill="none" stroke={ink.line} strokeWidth={2} />
                ))}
            </g>
          )
        }),
      )}
      {zones.map(({ name, box: [l, t, r, b] }) => (
        <g key={name} pointerEvents="none">
          <rect x={left + l * size + 3} y={t * size + 3} width={(r - l + 1) * size - 6} height={(b - t + 1) * size - 6} rx={12} fill="none" stroke={ink.quiet} strokeWidth={2} strokeDasharray="4 6" />
          <text x={left + l * size + 12} y={t * size + 22} fontSize={fit(name, 16, (r - l + 1) * size - 20)} fontWeight={600} fill={ink.quiet}>
            {name}
          </text>
        </g>
      ))}
      {watcher &&
        people.map((p, i) => {
          const how = view[i] as Seen | '-' | undefined
          if (!how || how === '-' || secret(p.name)) return null
          const [[x0, y0], [x1, y1]] = [mid(at), mid(p.at)]
          return <line key={p.name} x1={x0} y1={y0} x2={x1} y2={y1} stroke={seen[how].color} strokeWidth={how === 'x' ? 3 : 4} strokeDasharray={seen[how].dash} strokeLinecap="round" pointerEvents="none" />
        })}
      {people.map((p) => {
        const [x, y] = mid(spot(p.name, p.at))
        const me = p.name === sight
        const r = size * 0.33
        const name = fit(p.name, 15, size * 2.4)
        return (
          <g key={p.name} tabIndex={me && play ? 0 : undefined} role={me && play ? 'application' : undefined} aria-label={me && play ? `${p.name}. Move with the arrow keys` : undefined} onKeyDown={me && play ? onKey : undefined}>
            <circle cx={x} cy={y} r={r} fill={p.side ? ink.theirs : ink.yours} stroke={me ? ink.light : ink.table} strokeWidth={me ? 5 : 3} />
            <text x={x} y={y + r * 0.36} textAnchor="middle" fontSize={r * 0.95} fontWeight={700} fill={ink.table}>
              {initials(p.name, people.map((q) => q.name))}
            </text>
            <text x={x} y={y + r + name + 1} textAnchor="middle" fontSize={name} fontWeight={600} fill={ink.words} stroke={ink.table} strokeWidth={4} paintOrder="stroke">
              {p.name}
            </text>
          </g>
        )
      })}
      {watcher ? (
        <>
          <text x={0} y={high + 28} fontSize={18} fontWeight={700} fill={ink.light}>
            What {watcher.name} can see
          </text>
          {told.map(({ name, how }, i) => (
            <text key={name} x={(i % 3) * (WIDE / 3)} y={high + 56 + Math.floor(i / 3) * 28} fontSize={17} fill={ink.words}>
              {name}: {how ? seen[how].word : '?'}
            </text>
          ))}
          {!still && (
            <text x={WIDE} y={high + 28} textAnchor="end" fontSize={16} fill={ink.quiet}>
              Click a square to move {watcher.name}.
            </text>
          )}
        </>
      ) : (
        sides?.map((side, i) => (
          <g key={side}>
            <circle cx={9 + i * 220} cy={high + 24} r={8} fill={i ? ink.theirs : ink.yours} />
            <text x={26 + i * 220} y={high + 30} fontSize={17} fill={ink.words}>
              {side}
            </text>
          </g>
        ))
      )}
      {key.map(([mark, words], i) => (
        <g key={mark}>
          {mark === 'c' ? (
            <rect x={i * 150} y={keyY + 8} width={16} height={16} rx={4} fill={ink.dimLight} />
          ) : (
            <path d={`M${i * 150} ${keyY + 16}q5 -6 10 0t10 0`} fill="none" stroke={ink.line} strokeWidth={3} />
          )}
          <text x={i * 150 + 26} y={keyY + 22} fontSize={16} fill={ink.quiet}>
            {words}
          </text>
        </g>
      ))}
    </svg>
  )
}
