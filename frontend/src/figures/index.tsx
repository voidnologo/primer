import { useEffect, useRef, type ComponentType } from 'react'
import { flushSync } from 'react-dom'
import { createRoot } from 'react-dom/client'
import { ask, type Figure } from '../link'
import { Boxes } from './Boxes'
import { DiceOdds } from './DiceOdds'
import { Fretboard } from './Fretboard'
import { Map } from './Map'
import { Notation } from './Notation'
import { TurnOrder } from './TurnOrder'
import { WIDE, ink, reach } from './ink'

/** The figure library. To add one: draw it here, and give its fields and numbers to tools/primer_figures.py. */
const library: Record<string, ComponentType<{ fig: Figure; still: boolean; open: boolean }>> = {
  'dice-odds': DiceOdds,
  'turn-order': TurnOrder,
  boxes: Boxes,
  map: Map,
  fretboard: Fretboard,
  notation: Notation,
}

export function Drawing({ fig, open }: { fig: Figure; open: boolean }) {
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

/** The figure as a plain SVG file with its title and caption, on its own dark ground. */
function picture(fig: Figure): string | undefined {
  const Kind = library[fig.draw.kind]
  if (!Kind) return
  const box = document.createElement('div')
  const root = createRoot(box)
  flushSync(() => root.render(<Kind fig={fig} still open />))
  const art = box.querySelector('svg')!.cloneNode(true) as SVGSVGElement
  root.unmount()
  const tall = art.viewBox.baseVal.height || Number(art.getAttribute('viewBox')!.split(' ')[3])
  const title = wrap(fig.title, 32)
  const caption = fig.caption ? wrap(fig.caption.replace(/\[([^\]]+)\]\([^)]*\)/g, '$1').replace(/[*_`]/g, ''), 18) : []
  const top = MARGIN + title.length * 38 + caption.length * 26 + 22
  flushSync(() => {
    const frame = createRoot(box)
    frame.render(
      <svg xmlns="http://www.w3.org/2000/svg" viewBox={`0 0 ${WIDE + MARGIN * 2} ${top + tall + MARGIN - 10}`} width={WIDE + MARGIN * 2} height={top + tall + MARGIN - 10} fontFamily="Helvetica, Arial, sans-serif">
        <title>{fig.title}</title>
        <rect width="100%" height="100%" rx={24} fill={ink.table} />
        {title.map((line, i) => (
          <text key={line} x={MARGIN} y={MARGIN + 28 + i * 38} fontSize={32} fontWeight={700} fill={ink.words}>
            {line}
          </text>
        ))}
        {caption.map((line, i) => (
          <text key={line} x={MARGIN} y={MARGIN + title.length * 38 + 20 + i * 26} fontSize={18} fill={ink.quiet}>
            {line}
          </text>
        ))}
        <g transform={`translate(${MARGIN} ${top})`} dangerouslySetInnerHTML={{ __html: art.innerHTML }} />
      </svg>,
    )
  })
  return new XMLSerializer().serializeToString(box.querySelector('svg')!)
}

/** Sees that every figure has its still picture on disk, whatever the learner has looked at. */
export function useStills(figures: Figure[], kept: string[]) {
  const sent = useRef(new Set<string>())
  useEffect(() => {
    for (const fig of figures) {
      if (kept.includes(fig.id) || sent.current.has(fig.id)) continue
      sent.current.add(fig.id)
      // After this render, not during it: React will not draw one tree inside another.
      setTimeout(() => {
        const svg = picture(fig)
        if (svg) void ask('/still', { id: fig.id, svg }).catch(() => sent.current.delete(fig.id))
      })
    }
  }, [figures.length, kept])
}
