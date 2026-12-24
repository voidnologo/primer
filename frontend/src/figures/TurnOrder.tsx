import { useState } from 'react'
import type { Figure, Turns } from '../link'
import { Die, Press, WIDE, fit, ink } from './ink'

const ROW = 78
const BLOCKS = 340

export function TurnOrder({ fig, still, open }: { fig: Figure; still: boolean; open: boolean }) {
  const draw = fig.draw as Turns
  const { who, sides, die } = draw
  const start = who.findIndex((a) => a.name === draw.now)
  const [now, setNow] = useState(start)
  const spent = who.map((a) => (a.does ?? []).reduce((sum, [, cost]) => sum + cost, 0))
  const points = draw.points ?? Math.max(...spent)
  const unit = points ? BLOCKS / points : 0
  const last = now === who.length - 1
  let y = 44

  return (
    <svg viewBox={`0 0 ${WIDE} ${44 + who.length * ROW + who.filter((a) => a.note).length * 38 + 66}`} preserveAspectRatio="xMinYMin" role="group" aria-label={`Turn order. ${who[now]!.name} is acting`}>
      <text x={0} y={20} fontSize={20} fontWeight={700} fill={ink.light}>
        Round {draw.round ?? 1}
      </text>
      {who.map((a, i) => {
        const top = y
        y += ROW + (a.note ? 38 : 0)
        const acting = i === now
        const done = i < now
        const secret = !open && !!draw.hide?.includes(a.name)
        const name = acting ? ink.light : done ? ink.quiet : ink.words
        const seen = !secret && (acting || done)
        let at = WIDE - 16 - BLOCKS
        const blocks = seen ? (a.does ?? []).filter(([, cost]) => cost > 0) : []
        const free = seen ? (a.does ?? []).filter(([, cost]) => cost === 0).map(([what]) => what) : []
        const left = points - (seen ? spent[i]! : 0)
        return (
          <g key={a.name}>
            {acting && <rect x={0} y={top} width={WIDE} height={ROW + (a.note ? 34 : -4)} rx={20} fill={ink.raised} />}
            {a.score !== undefined && <Die x={16} y={top + 9} size={56} sides={die ?? 0} face={secret ? '?' : a.score} fill={acting ? ink.light : done ? ink.spent : ink.words} />}
            <text x={a.score === undefined ? 20 : 92} y={top + 35} fontSize={fit(a.name, 23, points ? 236 : 560)} fontWeight={700} fill={name}>
              {a.name}
            </text>
            <text x={a.score === undefined ? 20 : 92} y={top + 58} fontSize={fit([sides[a.side], ...free].join(' '), 16, points ? 240 : 560)} fill={ink.quiet}>
              {sides[a.side]}
              {acting ? ', acting now' : done ? ', done' : ''}
              {free.length ? `. Free: ${free.join(', ')}` : ''}
            </text>
            {blocks.map(([what, cost], k) => {
              const x = at
              const w = cost * unit - 6
              at += cost * unit
              return (
                <g key={k}>
                  <rect x={x} y={top + 14} width={w} height={46} rx={12} fill={acting ? (a.side ? ink.theirs : ink.yours) : ink.block} />
                  <text x={x + w / 2} y={top + 43} textAnchor="middle" fontSize={fit(what, 17, w - 10)} fontWeight={600} fill={acting ? ink.table : ink.words}>
                    {what}
                  </text>
                </g>
              )
            })}
            {Array.from({ length: left }, (_, k) => (
              <rect key={`left${k}`} x={at + k * unit + 1} y={top + 15} width={unit - 8} height={44} rx={12} fill="none" stroke={ink.line} strokeWidth={2} strokeDasharray="6 5" />
            ))}
            {secret && points > 0 && (
              <text x={WIDE - 16 - BLOCKS / 2} y={top + 47} textAnchor="middle" fontSize={28} fontWeight={700} fill={ink.light}>
                ?
              </text>
            )}
            {a.note && !secret && (
              <g>
                <rect x={92} y={top + ROW - 8} width={WIDE - 108} height={32} rx={10} fill={ink.light} />
                <text x={106} y={top + ROW + 14} fontSize={fit(a.note, 17, WIDE - 140)} fontWeight={600} fill={ink.table}>
                  {a.note}
                </text>
              </g>
            )}
          </g>
        )
      })}
      {points > 0 && (
        <text x={0} y={y + 42} fontSize={16} fill={ink.quiet}>
          Wider blocks cost more points. Dashed ones are unspent.
        </text>
      )}
      {!still && (
        <Press name={last ? 'Back to the start' : 'Next turn'} act={() => setNow(last ? 0 : now + 1)}>
          <rect x={WIDE - 172} y={y + 14} width={172} height={46} rx={16} fill={ink.yours} />
          <text x={WIDE - 86} y={y + 43} textAnchor="middle" fontSize={18} fontWeight={600} fill={ink.table}>
            {last ? 'Back to the start' : 'Next turn'}
          </text>
        </Press>
      )}
    </svg>
  )
}
