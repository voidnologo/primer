import { useState } from 'react'
import type { Figure, Notation as Draw } from '../link'
import { Step, WIDE, ink } from './ink'

type Note = { bar: number; beat: number; beats: number; name?: string; step?: number; string?: number; fret?: number }
const LINE = 15
const TOP = 58
const START = 96

/** How a rest of so many quarter notes looks, drawn around the middle of the staff. */
function Rest({ x, y, long, color }: { x: number; y: number; long: number; color: string }) {
  if (long >= 2) return <rect x={x - 10} y={long >= 4 ? y - LINE : y - 8} width={20} height={8} fill={color} />
  if (long >= 1) return <path d={`M${x - 5} ${y - 22}l10 13q-9 7 1 18q-12 -4 -7 8q-10 -9 2 -14l-9 -12q8 -5 3 -13z`} fill={color} />
  return <path d={`M${x + 7} ${y - 12}l-8 28M${x + 7} ${y - 12}q-6 7 -12 2`} fill="none" stroke={color} strokeWidth={3} strokeLinecap="round" />
}

export function Notation({ fig, still, open }: { fig: Figure; still: boolean; open: boolean }) {
  const { time = [4, 4], clef = 'bass', show = 'both', hide = [], strings } = fig.draw as Draw
  const notes = fig.extra as Note[]
  const [at, setAt] = useState(still ? -1 : 0)
  const staff = show !== 'tab'
  const tab = show !== 'staff'
  const lines = strings?.length ?? 4
  const bottom = TOP + LINE * 4
  const low = Math.min(0, ...notes.map((n) => n.step ?? 0))
  const nameY = staff ? bottom + Math.max(46, 30 - low * (LINE / 2)) : 30
  const tabTop = nameY + 34
  const tabEnd = tab ? tabTop + (lines - 1) * 24 : nameY - 6
  const countY = tabEnd + 40
  const whole = 4 / time[1]

  // Longer notes get more room, though not in full proportion, so short ones never crowd.
  const weights = notes.map((n) => 1 + n.beats * 0.5)
  const bars = notes.at(-1)!.bar
  const unit = (WIDE - START - bars * 14) / weights.reduce((a, b) => a + b, 0)
  let x = START
  const spots = notes.map((n, i) => {
    if (i && n.bar !== notes[i - 1]!.bar) x += 14
    const here = x + (weights[i]! * unit) / 2
    x += weights[i]! * unit
    return here
  })
  const ends = notes.flatMap((n, i) => (i === notes.length - 1 ? [WIDE - 2] : n.bar !== notes[i + 1]!.bar ? [(spots[i]! + (weights[i]! * unit) / 2) + 7] : []))

  // A sharp or flat holds until the bar line, so it is written once, and cancelled with a natural.
  const signs: Record<string, string> = {}
  const marks = notes.map((n) => {
    if (n.step === undefined) return ''
    const key = `${n.bar},${n.step}`
    const sign = n.name!.slice(1)
    const was = signs[key] ?? ''
    signs[key] = sign
    return sign === was ? '' : sign || '♮'
  })
  let played = 0

  return (
    <svg viewBox={`0 0 ${WIDE} ${countY + (still ? 14 : 62)}`} preserveAspectRatio="xMinYMin" role="group" aria-label={`Music: ${notes.map((n, i) => (n.name === undefined ? 'rest' : !open && hide.includes(notes.slice(0, i + 1).filter((m) => m.name).length) ? 'hidden' : n.name)).join(' ')}`}>
      {at >= 0 && <rect x={spots[at]! - 21} y={4} width={42} height={countY - 22} rx={14} fill={ink.raised} />}
      {staff && (
        <>
          {[0, 1, 2, 3, 4].map((i) => <line key={i} x1={0} x2={WIDE} y1={TOP + i * LINE} y2={TOP + i * LINE} stroke={ink.line} strokeWidth={1.5} />)}
          {clef === 'bass' ? (
            <g fill={ink.words}>
              <circle cx={14} cy={TOP + LINE} r={6.5} />
              <path d={`M9 ${TOP + LINE - 2}C9 ${TOP - 8} 42 ${TOP - 8} 42 ${TOP + LINE + 5}C42 ${TOP + 38} 26 ${TOP + 50} 8 ${TOP + 58}C24 ${TOP + 44} 33 ${TOP + 34} 33 ${TOP + LINE + 3}C33 ${TOP - 1} 16 ${TOP - 1} 13 ${TOP + LINE - 4}z`} />
              <circle cx={51} cy={TOP + LINE / 2} r={3.4} />
              <circle cx={51} cy={TOP + LINE * 1.5} r={3.4} />
            </g>
          ) : (
            <path d={`M26 ${TOP + 80}C12 ${TOP + 82} 14 ${TOP + 66} 23 ${TOP + 70}M26 ${TOP + 80}C36 ${TOP + 78} 32 ${TOP + 62} 24 ${TOP + 8}C20 ${TOP - 22} 38 ${TOP - 30} 36 ${TOP - 8}C34 ${TOP + 12} 8 ${TOP + 22} 9 ${TOP + 44}C10 ${TOP + 62} 44 ${TOP + 64} 44 ${TOP + 44}C43 ${TOP + 28} 20 ${TOP + 28} 20 ${TOP + 44}C20 ${TOP + 50} 24 ${TOP + 53} 28 ${TOP + 53}`} fill="none" stroke={ink.words} strokeWidth={4} strokeLinecap="round" />
          )}
          {time.map((n, i) => (
            <text key={i} x={74} y={TOP + LINE * (i ? 4 : 2) - 2} textAnchor="middle" fontSize={34} fontWeight={700} fill={ink.words}>
              {n}
            </text>
          ))}
        </>
      )}
      {tab && (
        <>
          {Array.from({ length: lines }, (_, i) => <line key={i} x1={0} x2={WIDE} y1={tabTop + i * 24} y2={tabTop + i * 24} stroke={ink.line} strokeWidth={1.5} />)}
          <rect x={4} y={tabTop - 4} width={42} height={tabEnd - tabTop + 8} fill={ink.table} />
          {['T', 'A', 'B'].map((t, i) => (
            <text key={t} x={25} y={(tabTop + tabEnd) / 2 - 15 + i * 22} textAnchor="middle" fontSize={21} fontWeight={700} fill={ink.quiet}>
              {t}
            </text>
          ))}
        </>
      )}
      {ends.map((end) => (
        <g key={end} stroke={ink.line} strokeWidth={2.5}>
          {staff && <line x1={end} x2={end} y1={TOP} y2={bottom} />}
          {tab && <line x1={end} x2={end} y1={tabTop} y2={tabEnd} />}
        </g>
      ))}
      {notes.map((n, i) => {
        const px = spots[i]!
        const now = i === at
        const color = now ? ink.light : ink.words
        const long = n.beats * whole
        const count = n.beat % 1 ? '&' : String(n.beat)
        const beat = (
          <text x={px} y={countY} textAnchor="middle" fontSize={17} fill={now ? ink.light : ink.quiet}>
            {count}
          </text>
        )
        if (n.step === undefined)
          return (
            <g key={i}>
              {staff ? <Rest x={px} y={TOP + LINE * 2} long={long} color={color} /> : <text x={px} y={nameY} textAnchor="middle" fontSize={17} fill={color}>rest</text>}
              {[3, 1.5, 0.75].includes(long) && staff && <circle cx={px + 15} cy={TOP + LINE * 1.5} r={3} fill={color} />}
              {beat}
            </g>
          )
        const order = ++played
        const secret = !open && hide.includes(order)
        const y = bottom - (n.step * LINE) / 2
        const up = n.step < 4
        const stem = px + (up ? 9 : -9)
        const tip = y + (up ? -52 : 52)
        const flags = long < 0.5 ? 2 : long < 1 ? 1 : 0
        const ledgers = [-2, -4, -6, -8, 10, 12, 14, 16].filter((l) => (l < 0 ? n.step! <= l : n.step! >= l))
        const tabY = tabEnd - (n.string! - 1) * 24
        return (
          <g key={i}>
            {staff && (
              <>
                {ledgers.map((l) => <line key={l} x1={px - 17} x2={px + 17} y1={bottom - (l * LINE) / 2} y2={bottom - (l * LINE) / 2} stroke={ink.line} strokeWidth={2} />)}
                <ellipse cx={px} cy={y} rx={9.5} ry={6.8} transform={`rotate(-20 ${px} ${y})`} fill={long >= 2 ? 'none' : color} stroke={color} strokeWidth={3} />
                {long < 4 && <line x1={stem} x2={stem} y1={y + (up ? -3 : 3)} y2={tip} stroke={color} strokeWidth={2.6} />}
                {Array.from({ length: flags }, (_, k) => {
                  const f = tip + (up ? k * 12 : -k * 12)
                  return <path key={k} d={`M${stem} ${f}q3 ${up ? 12 : -12} 13 ${up ? 17 : -17}q4 ${up ? 6 : -6} -1 ${up ? 13 : -13}`} fill="none" stroke={color} strokeWidth={3.4} strokeLinecap="round" />
                })}
                {[3, 1.5, 0.75].includes(long) && <circle cx={px + 18} cy={n.step % 2 ? y : y - LINE / 2} r={3} fill={color} />}
                {marks[i] && (
                  <text x={px - 20} y={y + 8} textAnchor="middle" fontSize={24} fill={color}>
                    {secret ? '' : marks[i]}
                  </text>
                )}
              </>
            )}
            <text x={px} y={nameY} textAnchor="middle" fontSize={18} fontWeight={600} fill={secret ? ink.light : color}>
              {secret ? '?' : n.name}
            </text>
            {tab && (
              <>
                <rect x={px - 11} y={tabY - 11} width={22} height={22} fill={now ? ink.raised : ink.table} />
                <text x={px} y={tabY + 7} textAnchor="middle" fontSize={20} fontWeight={700} fill={color}>
                  {n.fret}
                </text>
              </>
            )}
            {beat}
          </g>
        )
      })}
      <text x={25} y={countY} textAnchor="middle" fontSize={16} fill={ink.quiet}>
        Count
      </text>
      {!still && <Step y={countY + 14} name={at === notes.length - 1 ? 'Start again' : 'Next note'} act={() => setAt((at + 1) % notes.length)} />}
    </svg>
  )
}
