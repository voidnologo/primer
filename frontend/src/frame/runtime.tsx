/** What a custom figure is given to draw with. It runs beside the figure's code inside the sealed frame. */
import htm from 'htm'
import * as React from 'react'
import { flushSync } from 'react-dom'
import { createRoot, type Root } from 'react-dom/client'
import { ink, wear } from '../figures/ink'

type Props = { data: object; still: boolean; open: boolean }
const say = (m: object) => parent.postMessage({ primer: 1, ...m }, '*')
const fail = (e: unknown) => say({ type: 'error', message: e instanceof Error ? `${e.name}: ${e.message}` : String(e) })
let Figure: React.ComponentType<Props> | undefined
let root: Root | undefined

class Guard extends React.Component<{ children: React.ReactNode }> {
  state = { broken: false }
  static getDerivedStateFromError = () => ({ broken: true })
  componentDidCatch = fail
  render = () => (this.state.broken ? null : this.props.children)
}

const { useState, useMemo, useEffect, useRef } = React
Object.assign(self, {
  Primer: { html: htm.bind(React.createElement), useState, useMemo, useEffect, useRef, ink, figure: (f: typeof Figure) => void (Figure = f) },
})
addEventListener('error', (e) => fail(e.message))
addEventListener('unhandledrejection', (e) => fail(e.reason))
addEventListener('message', ({ source, data: m }) => {
  if (source !== parent || m?.primer !== 1) return
  if (m.type === 'ping') say({ type: 'pong' })
  if (m.type === 'draw') {
    if (!Figure) return fail('the code never called Primer.figure')
    wear(m.look === 'day' ? 'day' : 'night')
    Object.assign(document.documentElement.style, { background: ink.table, color: ink.words, colorScheme: m.look === 'day' ? 'light' : 'dark' })
    document.body.style.background = ink.table
    const It = Figure
    root ??= createRoot(document.body.appendChild(document.createElement('div')))
    document.body.lastElementChild!.setAttribute('style', 'height:100%')
    flushSync(() => root!.render(<Guard><It data={m.data} still={!!m.still} open={!!m.open} /></Guard>))
    const box = document.querySelector('svg')?.viewBox.baseVal
    if (box?.width && box.height) say({ type: 'size', wide: box.width, tall: box.height })
    else if (document.querySelector('svg')) fail('the svg needs a viewBox, such as "0 0 700 460"')
    else fail('it drew no svg')
  }
  if (m.type === 'still') say({ type: 'still', svg: new XMLSerializer().serializeToString(document.querySelector('svg')!) })
})
addEventListener('load', () => say({ type: 'ready' }))
