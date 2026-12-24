import { createContext, use, useEffect, useRef, type ComponentType } from 'react'
import { flushSync } from 'react-dom'
import { createRoot } from 'react-dom/client'
import { ask, type Custom, type Figure, type State } from '../link'
import { Boxes } from './Boxes'
import { Sealed, tryOut } from './Sealed'
import { DiceOdds } from './DiceOdds'
import { Fretboard } from './Fretboard'
import { Map } from './Map'
import { Notation } from './Notation'
import { TurnOrder } from './TurnOrder'
import { WIDE, ink, reach, wear, type Look } from './ink'
import { Model } from './Model'

/** The figure library. To add one: draw it here, and give its fields and numbers to tools/primer_figures.py. */
const library: Record<string, ComponentType<{ fig: Figure; still: boolean; open: boolean }>> = {
  'dice-odds': DiceOdds,
  'turn-order': TurnOrder,
  boxes: Boxes,
  map: Map,
  fretboard: Fretboard,
  notation: Notation,
  model: Model,
}

/** Where the custom figures of the lesson being shown live. */
export const Home = createContext('')
export const homeOf = (frames: string, rel: string) => `${frames}/${rel}`

export function Drawing({ fig, open }: { fig: Figure; open: boolean }) {
  const home = use(Home)
  if (fig.draw.kind === 'custom') return <Sealed src={`${home}/${fig.id}`} data={fig.draw.data ?? {}} open={open} says={fig.draw.says} />
  const Kind = library[fig.draw.kind]
  return Kind ? <Kind fig={fig} still={false} open={open} /> : <p>This figure needs a newer Primer. Run /primer update.</p>
}

const MARGIN = 36

function wrap(text: string, size: number): string[] {
  const out = ['']
  for (const word of text.split(/\s+/)) {
    const line = `${out.at(-1)} ${word}`.trim()
    if (reach(line, size) > WIDE && out.at(-1)) out.push(word)
    else out[out.length - 1] = line
  }
  return out
}

/** Saved pictures always wear the night look, whichever one the learner is using, so a set of articles matches. */
function atNight<T>(draw: () => T): T {
  wear('night')
  try {
    return draw()
  } finally {
    wear(look())
  }
}
export const look = (): Look => (document.documentElement.dataset.look === 'day' ? 'day' : 'night')

/** One of the library's figures as bare SVG. */
function drawn(fig: Figure): string | undefined {
  const Kind = library[fig.draw.kind]
  if (!Kind) return
  const box = document.createElement('div')
  const root = createRoot(box)
  atNight(() => flushSync(() => root.render(<Kind fig={fig} still open />)))
  const svg = new XMLSerializer().serializeToString(box.querySelector('svg')!)
  root.unmount()
  return svg
}

/** A drawing with its title and caption, on its own dark ground. The drawing may come from a sealed
 *  frame, so it is only ever handled as text here, never put into this page. */
export function framed(svg: string, title: string, caption = ''): string {
  const art = new DOMParser().parseFromString(svg, 'image/svg+xml').documentElement
  const [, , w = WIDE, h = 400] = (art.getAttribute('viewBox') ?? '').split(/[ ,]+/).map(Number)
  const heading = wrap(title, 32)
  const under = caption ? wrap(caption.replace(/\[([^\]]+)\]\([^)]*\)/g, '$1').replace(/[*_`]/g, ''), 18) : []
  const top = MARGIN + heading.length * 38 + under.length * 26 + 22
  const scale = WIDE / w
  const tall = Math.ceil(top + h * scale + MARGIN - 10)
  const box = document.createElement('div')
  const root = createRoot(box)
  atNight(() =>
    flushSync(() =>
      root.render(
        <svg xmlns="http://www.w3.org/2000/svg" viewBox={`0 0 ${WIDE + MARGIN * 2} ${tall}`} width={WIDE + MARGIN * 2} height={tall} fontFamily="Helvetica, Arial, sans-serif">
          <title>{title}</title>
          <rect width="100%" height="100%" rx={24} fill={ink.table} />
          {heading.map((line, i) => (
            <text key={i} x={MARGIN} y={MARGIN + 28 + i * 38} fontSize={32} fontWeight={700} fill={ink.words}>
              {line}
            </text>
          ))}
          {under.map((line, i) => (
            <text key={i} x={MARGIN} y={MARGIN + heading.length * 38 + 20 + i * 26} fontSize={18} fill={ink.quiet}>
              {line}
            </text>
          ))}
          <g id="art" transform={`translate(${MARGIN} ${top}) scale(${scale})`} />
        </svg>,
      ),
    ),
  )
  const outer = new XMLSerializer().serializeToString(box.querySelector('svg')!)
  root.unmount()
  const inner = [...art.childNodes].map((n) => new XMLSerializer().serializeToString(n)).join('')
  return outer.replace(/(<g id="art"[^>]*?)\/?>(<\/g>)?/, (_, start: string) => `${start}>${inner}</g>`)
}

/** Draws a custom figure out of sight when the session asks whether one works. */
export function useTrials(state: State) {
  const { trying, frames, rel } = state
  useEffect(() => {
    if (!trying) return
    void tryOut(`${homeOf(frames, rel)}/${trying.id}`, trying.data).then(
      (svg) => ask('/tried', { n: trying.n, ok: true, svg: framed(svg, trying.id) }),
      (e: Error) => ask('/tried', { n: trying.n, ok: false, message: e.message }),
    )
  }, [trying])
}

/** Sees that every figure has its still picture on disk, whatever the learner has looked at. */
export function useStills(figures: Figure[], state: State) {
  const kept = state.stills
  const sent = useRef(new Set<string>())
  useEffect(() => {
    for (const fig of figures) {
      if (kept.includes(fig.id) || sent.current.has(fig.id)) continue
      sent.current.add(fig.id)
      // After this render, not during it: React will not draw one tree inside another.
      setTimeout(async () => {
        try {
          const custom = fig.draw.kind === 'custom' ? (fig.draw as Custom) : undefined
          const svg = custom ? await tryOut(`${homeOf(state.frames, state.rel)}/${fig.id}`, custom.data ?? {}) : drawn(fig)
          if (svg) await ask('/still', { id: fig.id, svg: framed(svg, fig.title, fig.caption) })
        } catch {
          sent.current.delete(fig.id)
        }
      })
    }
  }, [figures.length, kept])
}
