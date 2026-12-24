import { useState } from 'react'
import type { Figure, Odds } from '../link'
import { Die, Press, WIDE, fit, ink, reach } from './ink'

const TALL = 610
const FLOOR = 540
const whole = (percent: unknown) => `${Math.round(Number(percent))}%`

/** Faces that fit the story: misses at first when a second try is on offer, a six in reach after it. */
function faces(count: number, sides: number, hit: number, need: number, lucky: boolean): number[] {
  const misses = [3, 1, 5, 2, 4, 1, 3, 2, 5, 4, 1, 2].map((f) => ((f - 1) % Math.max(1, hit - 1)) + 1)
  return misses.slice(0, count).map((miss, i) => (lucky && i < need ? sides : miss))
}

export function DiceOdds({ fig, still, open }: { fig: Figure; still: boolean; open: boolean }) {
  const draw = fig.draw as Odds
  const { sides = 6, need = 1, again } = draw
  const hit = draw.hit ?? sides
  const [dice, setDice] = useState(draw.dice)
  const [second, setSecond] = useState(true)
  const rows = fig.table.slice(1)
  const hidden = (n: number) => !open && !!draw.hide?.includes(n)
  const twice = !!again && second
  const now = rows[dice - 1]!
  const chance = hidden(dice) ? '?' : whole(now[twice ? 2 : 1])

  const ghosts = dice === draw.dice ? Math.max(0, (draw.was ?? 0) - dice) : 0
  const shown = faces(dice, sides, hit, Math.min(need, dice), !hidden(dice) && (!again || twice))
  const size = Math.min(86, (WIDE - 14 * (dice + ghosts - 1)) / (dice + ghosts))
  const step = WIDE / rows.length
  const wide = Math.min(step - 10, 90)
  const high = (percent: unknown) => Number(percent) * 2.35
  const what = `at least ${need === 1 ? 'one' : need} ${hit === sides ? sides === 6 ? (need === 1 ? 'six' : 'sixes') : need === 1 ? sides : `${sides}s` : `at ${hit} or more`}`
  const dieWord = dice === 1 ? '1 die' : `${dice} dice`
  const numberWide = reach(chance, 76) * 1.25 + 18
  const switchAt = WIDE - 300

  return (
    <svg viewBox={`0 0 ${WIDE} ${TALL}`} preserveAspectRatio="xMinYMin" role="group" aria-label={`${dieWord}: ${chance} chance of ${what}`}>
      {[...shown, ...Array<number>(ghosts).fill(0)].map((face, i) => (
        <Die key={i} x={i * (size + 14)} y={14} size={size} sides={sides} face={face || ''} empty={!face} turn={[-5, 3, -2, 6, -4, 2][i % 6]} fill={face >= hit ? ink.light : ink.words} />
      ))}
      <text x={0} y={206} fontSize={76} fontWeight={700} fill={ink.light}>
        {chance}
      </text>
      <text x={numberWide} y={176} fontSize={20} fill={ink.words}>
        chance of {what}
      </text>
      <text x={numberWide} y={204} fontSize={20} fill={ink.words}>
        with {dieWord}
        {twice ? ' and a second try' : ''}
      </text>
      {again && !still && (
        <g transform={`translate(${switchAt} 224)`}>
          <rect width={300} height={46} rx={16} fill={ink.room} />
          {['First roll', again].map((name, i) => {
            const on = second === !!i
            return (
              <Press key={name} name={name} on={on} act={() => setSecond(!!i)}>
                <rect x={4 + i * 146} y={4} width={146} height={38} rx={12} fill={on ? ink.light : ink.room} />
                <text x={77 + i * 146} y={29} textAnchor="middle" fontSize={fit(name, 17, 130)} fill={on ? ink.table : ink.words}>
                  {name}
                </text>
              </Press>
            )
          })}
        </g>
      )}
      {rows.map(([n, first, after]) => {
        const count = Number(n)
        const on = count === dice
        const x = (count - 0.5) * step - wide / 2
        const base = high(first)
        const gain = twice ? high(after) - base : 0
        const top = FLOOR - base - gain
        const tag = on ? ink.light : ink.words
        const mid = x + wide / 2
        return (
          <Press key={n} name={`${count === 1 ? '1 die' : `${count} dice`}, ${hidden(count) ? 'hidden for now' : whole(twice ? after : first)}`} on={on} act={still ? undefined : () => setDice(count)}>
            <rect x={x} y={270} width={wide} height={FLOOR - 240} fill={ink.table} fillOpacity={0} />
            {hidden(count) ? (
              <>
                <rect x={x + 1} y={FLOOR - 90} width={wide - 2} height={90} rx={10} fill="none" stroke={on ? ink.light : ink.line} strokeWidth={2} strokeDasharray="6 5" />
                <text x={mid} y={FLOOR - 34} textAnchor="middle" fontSize={32} fontWeight={700} fill={tag}>
                  ?
                </text>
              </>
            ) : (
              <>
                <rect x={x} y={FLOOR - base} width={wide} height={base} rx={8} fill={on ? (twice ? ink.dimLight : ink.light) : ink.block} />
                {gain > 0 && <rect x={x} y={top} width={wide} height={Math.max(gain - 3, 1)} rx={Math.min(8, gain / 2)} fill={on ? ink.light : ink.yours} />}
                {twice && base > 34 && (
                  <text x={mid} y={FLOOR - base + 24} textAnchor="middle" fontSize={fit('100%', 16, wide)} fill={on ? ink.table : ink.quiet}>
                    {whole(first)}
                  </text>
                )}
                <text x={mid} y={top - 9} textAnchor="middle" fontSize={fit('100%', 18, wide)} fontWeight={600} fill={tag}>
                  {whole(twice ? after : first)}
                </text>
              </>
            )}
            <text x={mid} y={FLOOR + 26} textAnchor="middle" fontSize={18} fill={tag}>
              {n}
            </text>
          </Press>
        )
      })}
      <text x={0} y={FLOOR + 60} fontSize={16} fill={ink.quiet}>
        Dice rolled.{still ? '' : ' Pick a bar to try another number.'}
        {twice ? ` The bright part is what “${again}” adds.` : ''}
      </text>
    </svg>
  )
}
