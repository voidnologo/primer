import { useState } from 'react'
import type { Figure, Fretboard as Draw } from '../link'
import { Press, WIDE, fit, ink } from './ink'

const GAP = 54
const dots = [3, 5, 7, 9, 12, 15, 17, 19, 21, 24]
const tones = () => ({ root: ink.light, note: ink.yours, other: ink.words })

export function Fretboard({ fig, still, open }: { fig: Figure; still: boolean; open: boolean }) {
  const { notes, find, frets: [first, last] = [0, 12] } = fig.draw as Draw
  const names = fig.extra as string[][]
  const [tried, setTried] = useState<string[]>([])
  const strings = names.length
  const count = last - first + 1
  const wide = (WIDE - 34) / count
  const top = 22
  const deep = GAP * (strings - 1)
  const X = (fret: number) => 34 + (fret - first + 0.5) * wide
  const Y = (string: number) => top + (strings - string) * GAP
  const quiz = !!find && !open && !still
  const found = notes.filter((n) => tried.includes(`${n.string},${n.fret}`)).length

  return (
    <svg viewBox={`0 0 ${WIDE} ${top + deep + 98}`} preserveAspectRatio="xMinYMin" role="group" aria-label={quiz ? `Fretboard. Find ${find}` : `Fretboard. ${fig.table.slice(1).map((r) => `${r[2]}, string ${r[0]}, fret ${r[1]}`).join('; ')}`}>
      {dots.filter((f) => f >= first && f <= last).map((f) =>
        (f % 12 ? [0.5] : [0.25, 0.75]).map((k) => <circle key={`${f}${k}`} cx={X(f)} cy={top + deep * k} r={8} fill={ink.raised} />),
      )}
      {Array.from({ length: count }, (_, i) => first + i).map((f) => (
        <g key={f}>
          <line x1={34 + (f - first + 1) * wide} x2={34 + (f - first + 1) * wide} y1={top} y2={top + deep} stroke={f === 0 ? ink.words : ink.line} strokeWidth={f === 0 ? 7 : 2} />
          <text x={X(f)} y={top + deep + 48} textAnchor="middle" fontSize={16} fill={ink.quiet}>
            {f === 0 ? 'open' : f}
          </text>
        </g>
      ))}
      {names.map((row, i) => (
        <g key={i}>
          <line x1={34} x2={WIDE} y1={Y(i + 1)} y2={Y(i + 1)} stroke={ink.quiet} strokeWidth={5 - (i * 3) / strings} />
          <text x={0} y={Y(i + 1) + 7} fontSize={20} fontWeight={700} fill={ink.words}>
            {(fig.draw as Draw).strings?.[i]?.replace(/\d/, '').replace('#', '♯').replace('b', '♭') ?? 'EADG'[i]}
          </text>
          {row.map((name, k) => {
            const fret = first + k
            const key = `${i + 1},${fret}`
            const note = notes.find((n) => n.string === i + 1 && n.fret === fret)
            const picked = tried.includes(key)
            const shown = picked || (!!note && !quiz)
            const miss = picked && !note
            const words = note?.label && !quiz ? note.label : name
            return (
              <Press key={key} name={`String ${i + 1}, fret ${fret}${shown ? `, ${name}` : ''}`} act={still ? undefined : () => setTried((t) => (t.includes(key) ? t.filter((v) => v !== key) : [...t, key]))}>
                <rect x={X(fret) - wide / 2} y={Y(i + 1) - GAP / 2} width={wide} height={GAP} fill={ink.table} fillOpacity={0} />
                {shown && (
                  <>
                    <circle cx={X(fret)} cy={Y(i + 1)} r={Math.min(20, wide / 2 - 1)} fill={miss ? ink.table : tones()[note?.tone ?? 'note']} stroke={miss ? (quiz ? ink.theirs : ink.quiet) : ink.table} strokeWidth={3} />
                    <text x={X(fret)} y={Y(i + 1) + 6} textAnchor="middle" fontSize={fit(words, 18, 30)} fontWeight={700} fill={miss ? ink.words : ink.table}>
                      {words}
                    </text>
                  </>
                )}
              </Press>
            )
          })}
        </g>
      ))}
      <text x={0} y={top + deep + 86} fontSize={quiz ? 20 : 16} fontWeight={quiz ? 700 : 400} fill={quiz ? ink.light : ink.quiet}>
        {quiz ? `Find ${find}: ${found} of ${notes.length}` : still ? 'The lowest string is at the bottom, as in tab.' : 'The lowest string is at the bottom, as in tab. Pick any place to see its note.'}
      </text>
    </svg>
  )
}
