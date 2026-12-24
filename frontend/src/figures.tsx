// The figure library. The agent sends a spec; nothing here is written during a lesson.
import { useEffect, useId, useRef, useState } from 'react'
import { animate, useReducedMotion } from 'motion/react'
import { Mafs, Coordinates, Plot, Point, Line } from 'mafs'
import 'mafs/core.css'

export type IsostasySpec = {
  type: 'isostasy'
  id: string
  title: string
  block: string
  fluid: string
  ratio?: number
  thickness: number
  height: number
  maxHeight: number
  depthRange: number
  explore?: boolean
}
export type FretSpec = {
  type: 'fretboard'
  id: string
  title: string
  strings: string[]
  tuning: number[]
  frets: number
  marks: { string: number; fret: number; label: string }[]
  answer?: { string: number; fret: number; label: string }[]
  slide?: boolean
}
export type AdvantageSpec = {
  type: 'advantage'
  id: string
  title: string
  known: string
  asked: string
  knownPct: number
  askedPct?: number
  explore?: boolean
}
export type Spec = IsostasySpec | FretSpec | AdvantageSpec
/** `blank` holds the answer out; the spec itself arrives without it until the reveal. */
type Props<S, G> = { spec: S; blank: boolean; guess: G | null; setGuess: (g: G) => void; locked: boolean }

const W = 800,
  K = 5.2,
  SKY = 84,
  CX = W / 2
/** One smooth bump, used for the summit and for the root. */
const edge = (base: number, amp: number) => {
  let d = ''
  for (let i = 0; i <= 80; i++) {
    const x = i * 10,
      u = Math.abs(x - CX) / 250
    const y = base + (u < 1 ? (amp * (1 + Math.cos(Math.PI * u))) / 2 : 0)
    d += `${i ? 'L' : 'M'}${x} ${y.toFixed(1)}`
  }
  return d
}

/** `value` eased towards; instant when the viewer asked for less motion. */
function useEased(value: number) {
  const still = useReducedMotion()
  const [v, set] = useState(value)
  const cur = useRef(value)
  useEffect(() => {
    if (still) {
      cur.current = value
      set(value)
      return
    }
    const c = animate(cur.current, value, {
      type: 'spring',
      duration: 1.1,
      bounce: 0,
      onUpdate: (n) => {
        cur.current = n
        set(n)
      },
    })
    return () => c.stop()
  }, [value, still])
  return v
}

export function Isostasy({ spec, blank, guess, setGuess, locked }: Props<IsostasySpec, number>) {
  const uid = useId()
  const [h, setH] = useState(spec.height)
  const svg = useRef<SVGSVGElement>(null)
  const ratio = spec.ratio ?? 0
  const root = useEased(blank ? 0 : h * ratio),
    top = useEased(h)
  const base = SKY + spec.thickness * K,
    H = base + spec.depthRange * K + 24
  const drag = (e: React.PointerEvent) => {
    if (locked || !blank || (e.type === 'pointermove' && !e.buttons)) return
    if (e.type === 'pointerdown') (e.currentTarget as Element).setPointerCapture(e.pointerId)
    const r = svg.current!.getBoundingClientRect()
    setGuess(
      Math.round(Math.max(0, Math.min(spec.depthRange, (((e.clientY - r.top) * H) / r.height - base) / K))),
    )
  }
  const g = guess ?? 0,
    gy = base + g * K
  const say = blank
    ? `${spec.block} with a mountain ${h} km high. The underside is hidden.`
    : `A mountain ${h} km high sits on a root ${(h * ratio).toFixed(0)} km deep.`
  return (
    <div className="fig">
      <h2>{spec.title}</h2>
      <svg
        ref={svg}
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={say}
        style={{
          touchAction: blank && !locked ? 'none' : 'auto',
          cursor: blank && !locked ? 'ns-resize' : 'default',
        }}
        onPointerDown={drag}
        onPointerMove={drag}
      >
        <rect width={W} height={H} fill="var(--sky)" />
        <rect y={SKY + 10} width={W} height={H} fill="var(--mantle)" />
        <path
          d={`${edge(SKY, -top * K)}L${W} ${base}${edge(base, root * K)
            .replace('M', 'L')
            .split('L')
            .filter(Boolean)
            .reverse()
            .map((p) => 'L' + p)
            .join('')}Z`}
          fill="var(--crust)"
        />
        <text x="20" y={SKY + (spec.thickness * K) / 2}>
          {spec.block}
        </text>
        <text x="20" y={H - 24}>
          {spec.fluid}
        </text>
        <text x={CX} y={SKY - top * K - 12} textAnchor="middle">
          {h} km up
        </text>
        {guess !== null && (
          <path
            d={edge(base, g * K)}
            fill="none"
            stroke="var(--act)"
            strokeWidth="4"
            strokeDasharray="10 7"
          />
        )}
        {blank && !locked && (
          <g>
            <circle cx={CX} cy={gy} r="17" fill="var(--act)" />
            <path
              d={`M${CX - 6} ${gy - 3}l6 -6l6 6M${CX - 6} ${gy + 3}l6 6l6 -6`}
              fill="none"
              stroke="var(--act-ink)"
              strokeWidth="2.5"
            />
            <text x={CX + 30} y={gy + 6}>
              {guess === null ? 'Drag to your prediction' : `${g} km down`}
            </text>
          </g>
        )}
        {!blank && (
          <text x={CX} y={base + (root * K) / 2} textAnchor="middle">
            {(h * ratio).toFixed(0)} km down
          </text>
        )}
        {!blank && guess !== null && !spec.explore && (
          <text
            x={CX + 150}
            y={Math.min(H - 50, base + Math.max(g * K, 20) + 8)}
            style={{ fill: 'var(--ink)' }}
          >
            your line, {g} km
          </text>
        )}
      </svg>
      {blank && !locked && (
        <div className="ctl">
          <label htmlFor={uid}>
            <span>Depth of the crust under the peak</span>
            <b>{guess === null ? 'not set' : `${g} km`}</b>
          </label>
          <input
            id={uid}
            type="range"
            min="0"
            max={spec.depthRange}
            value={g}
            onChange={(e) => setGuess(+e.target.value)}
          />
        </div>
      )}
      {spec.explore && !blank && (
        <>
          <div className="ctl">
            <label htmlFor={uid}>
              <span>Mountain height</span>
              <b>{h} km</b>
            </label>
            <input
              id={uid}
              type="range"
              min="0"
              max={spec.maxHeight}
              step="0.5"
              value={h}
              onChange={(e) => setH(+e.target.value)}
            />
          </div>
          <div
            className="plot"
            role="img"
            aria-label={`Root depth rises in a straight line with height, ${ratio.toFixed(1)} km for each km.`}
          >
            <h2>Root depth (km) against mountain height (km)</h2>
            <Mafs
              height={210}
              viewBox={{ x: [0, spec.maxHeight], y: [0, spec.maxHeight * ratio], padding: 0.6 }}
              preserveAspectRatio={false}
              pan={false}
            >
              <Coordinates.Cartesian xAxis={{ lines: 1 }} yAxis={{ lines: 10 }} subdivisions={false} />
              <Plot.OfX y={(x) => x * ratio} color="var(--act)" weight={3} />
              <Line.Segment point1={[h, 0]} point2={[h, h * ratio]} color="var(--mut)" style="dashed" />
              <Point x={h} y={h * ratio} color="var(--act)" />
            </Mafs>
          </div>
        </>
      )}
    </div>
  )
}

const NAMES = ['C', 'C♯', 'D', 'D♯', 'E', 'F', 'F♯', 'G', 'G♯', 'A', 'A♯', 'B']
export const note = (m: number) => NAMES[m % 12]
let ac: AudioContext | undefined
/** A plucked string: a burst of noise fed round a short, slightly damped loop. */
function pluck(midi: number, delay = 0) {
  try {
    ac ??= new AudioContext()
    void ac.resume()
    const f = 440 * 2 ** ((midi - 69) / 12),
      r = ac.sampleRate,
      n = Math.round(r / f),
      b = ac.createBuffer(1, r * 1.6, r),
      d = b.getChannelData(0)
    for (let i = 0; i < d.length; i++)
      d[i] = i < n ? Math.random() * 2 - 1 : 0.4985 * (d[i - n] + d[i - n + 1 < i ? i - n + 1 : i - n])
    const s = ac.createBufferSource(),
      g = ac.createGain()
    s.buffer = b
    g.gain.value = 0.7
    s.connect(g).connect(ac.destination)
    s.start(ac.currentTime + delay)
  } catch {
    /* no audio: the figure still reads */
  }
}

export function Fretboard({
  spec,
  blank,
  guess,
  setGuess,
  locked,
}: Props<FretSpec, { string: number; fret: number }>) {
  const uid = useId()
  const [at, setAt] = useState(0)
  const live = !!spec.slide && !blank,
    open = blank && !locked
  const shown = [...spec.marks, ...(blank ? [] : (spec.answer ?? []))].map((m) =>
    live ? { ...m, fret: m.fret + at } : m,
  )
  const L = 54,
    FW = (800 - L) / spec.frets,
    SH = 58,
    T = 34,
    H = T + SH * 3 + 58,
    x = (f: number) => (f === 0 ? L / 2 : L + (f - 0.5) * FW),
    y = (s: number) => T + s * SH,
    n = (s: number, f: number) => spec.tuning[s] + f
  const lowest = Math.min(...spec.marks.map((m) => m.fret)),
    highest = Math.max(...[...spec.marks, ...(spec.answer ?? [])].map((m) => m.fret))
  const play = () =>
    shown
      .map((m) => n(m.string, m.fret))
      .sort((a, b) => a - b)
      .forEach((m, i) => pluck(m, i * 0.45))
  return (
    <div className="fig">
      <h2>{spec.title}</h2>
      <svg
        viewBox={`0 0 800 ${H}`}
        role="group"
        aria-label={`Bass neck, ${spec.frets} frets. ${shown.map((m) => `${m.label}: ${spec.strings[m.string]} string, fret ${m.fret}, ${note(n(m.string, m.fret))}`).join('. ')}.`}
      >
        <rect x={L} y={T - 24} width={800 - L} height={SH * 3 + 48} fill="var(--neck)" />
        {[3, 5, 7, 9]
          .filter((f) => f <= spec.frets)
          .map((f) => (
            <circle key={f} cx={x(f)} cy={T + SH * 1.5} r="9" fill="var(--inlay)" />
          ))}
        {Array.from({ length: spec.frets + 1 }, (_, f) => (
          <path
            key={f}
            d={`M${L + f * FW} ${T - 24}v${SH * 3 + 48}`}
            stroke={f ? 'var(--fret)' : 'var(--ink)'}
            strokeWidth={f ? 3 : 9}
          />
        ))}
        {spec.strings.map((s, i) => (
          <g key={i}>
            <path d={`M${L} ${y(i)}H800`} stroke="var(--string)" strokeWidth={2 + i * 1.3} />
            {!shown.some((m) => m.string === i && m.fret === 0) && (
              <text x="6" y={y(i) + 6}>
                {s}
              </text>
            )}
          </g>
        ))}
        {Array.from({ length: spec.frets }, (_, f) => (
          <text key={f} x={x(f + 1)} y={H - 8} textAnchor="middle" className="num">
            {f + 1}
          </text>
        ))}
        {guess && (
          <circle
            cx={x(guess.fret)}
            cy={y(guess.string)}
            r="25"
            fill={open ? 'var(--act)' : 'none'}
            stroke="var(--act)"
            strokeWidth="4"
            strokeDasharray={open ? undefined : '8 6'}
          />
        )}
        {guess && open && (
          <text
            x={x(guess.fret)}
            y={y(guess.string) + 6}
            textAnchor="middle"
            style={{ fill: 'var(--act-ink)' }}
          >
            {note(n(guess.string, guess.fret))}
          </text>
        )}
        {shown.map((m) => (
          <g
            key={m.label}
            style={{ translate: `${x(m.fret)}px ${y(m.string)}px`, transition: 'translate .3s' }}
          >
            <circle r="21" fill={m.label === 'Root' ? 'var(--root)' : 'var(--other)'} />
            <text y="6" textAnchor="middle" style={{ fill: '#1b2110' }}>
              {note(n(m.string, m.fret))}
            </text>
          </g>
        ))}
        {spec.strings.map((s, i) =>
          Array.from({ length: spec.frets + 1 }, (_, f) => (
            <rect
              key={`${i}-${f}`}
              x={f ? L + (f - 1) * FW : 0}
              y={y(i) - SH / 2}
              width={f ? FW : L}
              height={SH}
              fill="transparent"
              role="button"
              tabIndex={open ? 0 : -1}
              aria-label={`${s} string, ${f ? `fret ${f}` : 'open'}`}
              style={{ cursor: 'pointer' }}
              onClick={() => {
                pluck(n(i, f))
                if (open) setGuess({ string: i, fret: f })
              }}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault()
                  pluck(n(i, f))
                  if (open) setGuess({ string: i, fret: f })
                }
              }}
            />
          )),
        )}
      </svg>
      <div className="row">
        <button className="ref" onClick={play}>
          {shown.length > 1 ? 'Play these notes' : 'Play this note'}
        </button>
        <span className="wait">{shown.map((m) => `${m.label} ${note(n(m.string, m.fret))}`).join(', ')}</span>
      </div>
      {live && (
        <div className="ctl">
          <label htmlFor={uid}>
            <span>Slide the whole shape along the neck</span>
            <b>root {note(n(spec.marks[0].string, spec.marks[0].fret + at))}</b>
          </label>
          <input
            id={uid}
            type="range"
            min={1 - lowest}
            max={spec.frets - highest}
            value={at}
            onChange={(e) => setAt(+e.target.value)}
          />
        </div>
      )}
    </div>
  )
}

const one = (t: number) => (21 - t) / 20,
  two = (t: number) => 1 - ((t - 1) / 20) ** 2,
  pct = (p: number) => `${+(p * 100).toFixed(2)}%`
export function Advantage({ spec, blank, guess, setGuess, locked }: Props<AdvantageSpec, number>) {
  const uid = useId()
  const [t, setT] = useState(11)
  const a = spec.explore ? one(t) * 100 : spec.knownPct,
    b = useEased(blank ? 0 : spec.explore ? two(t) * 100 : (spec.askedPct ?? 0)),
    open = blank && !locked
  const row = (name: string, v: number, c: string, label: string) => (
    <svg viewBox="0 0 800 88" role="img" aria-label={`${name}: ${label}`} className="bar">
      <text x="0" y="24">
        {name}
      </text>
      <text x="800" y="24" textAnchor="end">
        {label}
      </text>
      <rect y="38" width="800" height="42" fill="var(--mine)" />
      <rect y="38" width={v * 8} height="42" fill={c} />
      {name === spec.asked && guess !== null && (
        <path d={`M${guess * 8} 32V86`} stroke="var(--act)" strokeWidth="5" strokeDasharray="9 6" />
      )}
    </svg>
  )
  return (
    <div className="fig">
      <h2>{spec.title}</h2>
      {row(spec.known, a, 'var(--other)', `${+a.toFixed(1)}%`)}
      {row(spec.asked, b, 'var(--root)', blank ? '?' : pct(b / 100))}
      {!blank && guess !== null && !spec.explore && (
        <p className="wait">The dashed mark is your guess, {guess}%.</p>
      )}
      {open && (
        <div className="ctl">
          <label htmlFor={uid}>
            <span>Your guess</span>
            <b>{guess === null ? 'not set' : `${guess}%`}</b>
          </label>
          <input
            id={uid}
            type="range"
            min="0"
            max="100"
            value={guess ?? 0}
            onChange={(e) => setGuess(+e.target.value)}
          />
        </div>
      )}
      {spec.explore && (
        <>
          <div className="ctl">
            <label htmlFor={uid}>
              <span>Number you need to roll</span>
              <b>{t} or more</b>
            </label>
            <input id={uid} type="range" min="2" max="20" value={t} onChange={(e) => setT(+e.target.value)} />
          </div>
          <div
            className="plot"
            role="img"
            aria-label="Chance of success falls as the target rises. Two dice stay above one die everywhere, by most in the middle."
          >
            <h2>Chance of success (%) against the number you need</h2>
            <Mafs
              height={230}
              viewBox={{ x: [0, 20.5], y: [-14, 104], padding: 0 }}
              preserveAspectRatio={false}
              pan={false}
            >
              <Coordinates.Cartesian xAxis={{ lines: 3 }} yAxis={{ lines: 25 }} subdivisions={false} />
              <Plot.OfX y={(x) => one(x) * 100} domain={[2, 20]} color="var(--other-line)" weight={3} />
              <Plot.OfX y={(x) => two(x) * 100} domain={[2, 20]} color="var(--root-line)" weight={4} />
              <Line.Segment
                point1={[t, one(t) * 100]}
                point2={[t, two(t) * 100]}
                color="var(--act)"
                weight={5}
              />
              <Point x={t} y={one(t) * 100} color="var(--act)" />
              <Point x={t} y={two(t) * 100} color="var(--act)" />
            </Mafs>
            <p className="wait">
              Upper line: two dice. Lower line: one die. The gap here is{' '}
              {+((two(t) - one(t)) * 100).toFixed(1)} points.
            </p>
          </div>
        </>
      )}
    </div>
  )
}

/** Spec type → component, and how a guess reads as the learner's answer. */
export const registry: Record<
  string,
  {
    view: React.ComponentType<Props<any, any>>
    hint: string
    read: (g: any, s: any) => string
    table?: (s: any) => string[][] | null
  }
> = {
  isostasy: {
    view: Isostasy,
    hint: 'Drag the line in the figure',
    read: (g) => `${g} km down`,
    table: (s: IsostasySpec) =>
      s.explore
        ? [
            ['Mountain height (km)', 'Root depth (km)'],
            ...Array.from({ length: s.maxHeight + 1 }, (_, h) => [
              `${h}`,
              `${+(h * (s.ratio ?? 0)).toFixed(1)}`,
            ]),
          ]
        : null,
  },
  fretboard: {
    view: Fretboard,
    hint: 'Tap a spot on the neck',
    read: (g, s: FretSpec) =>
      `${s.strings[g.string]} string, ${g.fret ? `fret ${g.fret}` : 'open'} (${note(s.tuning[g.string] + g.fret)})`,
    table: (s: FretSpec) => [
      ['Mark', 'String', 'Fret', 'Note'],
      ...[...s.marks, ...(s.answer ?? [])].map((m) => [
        m.label,
        s.strings[m.string],
        m.fret ? `${m.fret}` : 'open',
        note(s.tuning[m.string] + m.fret),
      ]),
    ],
  },
  advantage: {
    view: Advantage,
    hint: 'Set the slider to your guess',
    read: (g) => `${g}%`,
    table: (s: AdvantageSpec) =>
      s.explore
        ? [
            ['Number needed', s.known, s.asked, 'Gain in points'],
            ...Array.from({ length: 19 }, (_, i) => i + 2).map((t) => [
              `${t} or more`,
              pct(one(t)),
              pct(two(t)),
              `${+((two(t) - one(t)) * 100).toFixed(2)}`,
            ]),
          ]
        : null,
  },
}
