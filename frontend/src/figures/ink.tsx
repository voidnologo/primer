/** Shared parts for drawing figures. Every color, size and font is written on the shape itself, so
 *  the same drawing works on the page and as a plain SVG file that outlives primer. */
import type { KeyboardEvent, ReactNode } from 'react'

export const WIDE = 700
export type Look = 'night' | 'day'
const looks = {
  night: {
    table: '#0a2029',
    room: '#0f2f3a',
    raised: '#1b4754',
    block: '#24596a',
    line: '#5e8791',
    words: '#eaf3f1',
    quiet: '#a9c3c6',
    light: '#ffd166',
    dimLight: '#a8883f',
    yours: '#7fd1c3',
    theirs: '#ffa58f',
    spent: '#6f8f95',
  },
  day: {
    table: '#ffffff',
    room: '#e4eeed',
    raised: '#d3e3e2',
    block: '#b5d0d2',
    line: '#6a8f96',
    words: '#102f39',
    quiet: '#3d5b63',
    light: '#a34a00',
    dimLight: '#75410f',
    yours: '#0b6e61',
    theirs: '#b32d1c',
    spent: '#7c979d',
  },
} satisfies Record<Look, Record<string, string>>

/** The colors in use. Read them while drawing, never when the file loads: they change with the look. */
export const ink = { ...looks.night }
export const wear = (look: Look) => void Object.assign(ink, looks[look])

/** Shapes that act as buttons on the page and are plain shapes in a still. */
export function Press({ on, name, act, children }: { on?: boolean; name: string; act?: () => void; children: ReactNode }) {
  if (!act) return <g>{children}</g>
  const key = (e: KeyboardEvent) => {
    if (e.key !== 'Enter' && e.key !== ' ') return
    e.preventDefault()
    act()
  }
  return (
    <g role="button" tabIndex={0} aria-pressed={on} aria-label={name} onClick={act} onKeyDown={key} className="press">
      {children}
    </g>
  )
}

/** Roughly how wide a run of text is, for fitting it in a box before any font is known. */
export const reach = (text: string, size: number) => text.length * size * 0.56
export const fit = (text: string, size: number, room: number) => Math.min(size, +((size * room) / reach(text, size)).toFixed(1))

const pips: Record<number, [number, number][]> = {
  1: [[1, 1]],
  2: [[0, 0], [2, 2]],
  3: [[0, 0], [1, 1], [2, 2]],
  4: [[0, 0], [2, 0], [0, 2], [2, 2]],
  5: [[0, 0], [2, 0], [1, 1], [0, 2], [2, 2]],
  6: [[0, 0], [2, 0], [0, 1], [2, 1], [0, 2], [2, 2]],
} // prettier-ignore

/** A six-sided die shows pips; any other die, and a hidden one, shows its face in print. */
export function Die(p: { x: number; y: number; size: number; face: number | string; sides?: number; fill: string; turn?: number; empty?: boolean }) {
  const { x, y, size, face, sides = 6 } = p
  const spots = sides === 6 && typeof face === 'number' ? pips[face] : undefined
  const mark = p.empty ? ink.line : ink.table
  const half = size / 2
  return (
    <g transform={`translate(${x} ${y})${p.turn ? ` rotate(${p.turn} ${half} ${half})` : ''}`}>
      <rect width={size} height={size} rx={size * 0.23} fill={p.empty ? 'none' : p.fill} stroke={p.empty ? ink.line : 'none'} strokeWidth={2} strokeDasharray={p.empty ? '6 5' : undefined} />
      {spots?.map(([a, b]) => <circle key={`${a}${b}`} cx={size * (0.26 + a * 0.24)} cy={size * (0.26 + b * 0.24)} r={size * 0.083} fill={mark} />)}
      {!spots && (
        <text x={half} y={size * 0.67} textAnchor="middle" fontSize={size * 0.48} fontWeight={700} fill={mark}>
          {face}
        </text>
      )}
    </g>
  )
}

/** The one button most figures have, at the right edge. */
export function Step({ y, name, act }: { y: number; name: string; act: () => void }) {
  return (
    <Press name={name} act={act}>
      <rect x={WIDE - 172} y={y} width={172} height={46} rx={16} fill={ink.yours} />
      <text x={WIDE - 86} y={y + 29} textAnchor="middle" fontSize={18} fontWeight={600} fill={ink.table}>
        {name}
      </text>
    </Press>
  )
}
