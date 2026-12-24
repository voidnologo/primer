import { useEffect, useRef, useState } from 'react'
import { registry } from './figures'
import type { Figure } from './lesson'

/** A still picture of a figure, as a plain SVG file any viewer can open: shapes, text and
 *  literal colors, with no stylesheet, script, web font or trace of this page. It is what the
 *  written lesson keeps, so it has to outlive primer. */

const WIDTH = 800
const PAD = 16
const FONT = 'Helvetica, Arial, sans-serif'
const STYLES = [
  'fill', 'fill-opacity', 'stroke', 'stroke-width', 'stroke-opacity', 'stroke-dasharray', 'stroke-linecap',
  'stroke-linejoin', 'opacity', 'font-size', 'font-weight', 'text-anchor', 'dominant-baseline',
  'vector-effect', 'paint-order',
] // prettier-ignore
const KEEP = new Set([
  'x', 'y', 'x1', 'y1', 'x2', 'y2', 'cx', 'cy', 'r', 'rx', 'ry', 'd', 'dx', 'dy', 'points', 'width', 'height',
  'viewBox', 'preserveAspectRatio', 'id', 'patternUnits', 'patternContentUnits', 'patternTransform',
]) // prettier-ignore
const NS = 'http://www.w3.org/2000/svg'

function still(from: Element): SVGElement | null {
  if (from.getAttribute('role') === 'button') return null // a click target, not a drawing
  const css = getComputedStyle(from)
  if (css.display === 'none') return null
  const to = document.createElementNS(NS, from.tagName) as SVGElement
  for (const { name, value } of from.attributes) if (KEEP.has(name)) to.setAttribute(name, value)
  if (from.tagName !== 'svg' && from.tagName !== 'defs') {
    for (const name of STYLES) {
      const value = css.getPropertyValue(name)
      if (value && value !== 'normal' && value !== 'auto') to.setAttribute(name, value)
    }
    const move =
      css.translate !== 'none' ? `translate(${css.translate.replaceAll('px', '').split(' ').join(',')})` : ''
    const turn = css.transform !== 'none' ? css.transform : ''
    if (move || turn) to.setAttribute('transform', `${move} ${turn}`.trim())
  }
  for (const child of from.childNodes) {
    if (child.nodeType === Node.TEXT_NODE) to.append(child.textContent ?? '')
    else if (child instanceof SVGElement) {
      const copy = still(child)
      if (copy) to.append(copy)
    }
  }
  return to
}

function lines(text: string, size: number): string[] {
  const room = Math.floor((WIDTH - PAD * 2) / (size * 0.52))
  const out = ['']
  for (const word of text.trim().split(/\s+/)) {
    const line = `${out.at(-1)} ${word}`.trim()
    if (line.length > room && out.at(-1)) out.push(word)
    else out[out.length - 1] = line
  }
  return out
}

export function picture(fig: Element, blank: boolean): string {
  const root = document.createElementNS(NS, 'svg')
  let y = PAD
  const write = (text: string, size: number, weight: string) => {
    for (const line of lines(text, size)) {
      y += size * 1.35
      const t = document.createElementNS(NS, 'text')
      const attrs = {
        x: PAD,
        y: +(y - size * 0.3).toFixed(1),
        'font-size': size,
        'font-weight': weight,
        fill: '#1b2110',
      }
      for (const [k, v] of Object.entries(attrs)) t.setAttribute(k, String(v))
      t.append(line)
      root.append(t)
    }
    y += 6
  }
  for (const part of fig.querySelectorAll('h2, svg, p')) {
    if (part.parentElement?.closest('svg')) continue
    if (part instanceof SVGSVGElement) {
      const box = part.getBoundingClientRect()
      const copy = still(part)!
      if (!copy.hasAttribute('viewBox')) copy.setAttribute('viewBox', `0 0 ${box.width} ${box.height}`)
      const height = +(((WIDTH - PAD * 2) * box.height) / box.width).toFixed(1)
      for (const [k, v] of Object.entries({ x: PAD, y, width: WIDTH - PAD * 2, height }))
        copy.setAttribute(k, String(v))
      root.append(copy)
      y += height + 10
    } else
      write(part.textContent ?? '', part.tagName === 'H2' ? 20 : 16, part.tagName === 'H2' ? '700' : '400')
  }
  const height = Math.ceil(y + PAD - 10)
  root.setAttribute('viewBox', `0 0 ${WIDTH} ${height}`)
  root.setAttribute('width', String(WIDTH))
  root.setAttribute('height', String(height))
  root.setAttribute('font-family', FONT)
  root.setAttribute('data-state', blank ? 'blank' : 'shown')
  // Its own ground, so it reads the same on a dark page as on a light one.
  const ground = document.createElementNS(NS, 'rect')
  for (const [k, v] of Object.entries({ width: WIDTH, height, fill: '#ffffff' }))
    ground.setAttribute(k, String(v))
  root.prepend(ground)
  return new XMLSerializer().serializeToString(root)
}

/** Draws every figure once more, out of sight and in light colors, and hands over its picture.
 *  Working from the lesson rather than the screen means none is missed, whatever was looked at. */
export function Stills({
  figures,
  save,
}: {
  figures: Record<string, Figure>
  save: (id: string, svg: string, table: string[][] | null) => Promise<void>
}) {
  const done = useRef<Record<string, string>>({})
  const [tick, setTick] = useState(0)
  const box = useRef<HTMLDivElement>(null)
  const due = Object.entries(figures).find(
    ([id, f]) => f.spec.type in registry && done.current[id] !== JSON.stringify(f),
  )
  const [id, figure] = due ?? ['', null]
  const state = figure ? JSON.stringify(figure) : ''
  useEffect(() => {
    if (!figure) return
    let live = true
    // Two frames for layout, then a moment for the graphs, which size themselves after that.
    const timer = setTimeout(async () => {
      const fig = box.current?.querySelector('.fig')
      if (!live || !fig) return
      done.current[id] = state // once per state: a refused picture is reported, not retried forever
      await save(
        id,
        picture(fig, figure.blank),
        figure.blank ? null : (registry[figure.spec.type].table?.(figure.spec) ?? null),
      ).catch(() => {})
      if (live) setTick((n) => n + 1)
    }, 250)
    return () => {
      live = false
      clearTimeout(timer)
    }
  }, [id, state, tick]) // eslint-disable-line
  if (!figure) return null
  const View = registry[figure.spec.type].view
  return (
    <div ref={box} aria-hidden="true" inert className="stills">
      <View
        key={state}
        spec={figure.spec}
        blank={figure.blank}
        guess={figure.guess}
        locked
        setGuess={() => {}}
      />
    </div>
  )
}
