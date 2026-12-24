import * as React from 'react'
import { createRoot } from 'react-dom/client'
import htm from '/home/claude/spike/web/node_modules/htm/dist/htm.module.js'
const html = htm.bind(React.createElement)
const say = (m) => parent.postMessage({ primer: 1, ...m }, '*')
let figure = null, root = null
class Guard extends React.Component { state = { e: null }; static getDerivedStateFromError(e) { return { e } } componentDidCatch(e) { say({ type: 'error', message: String(e) }) } render() { return this.state.e ? null : this.props.children } }
self.Primer = { html, useState: React.useState, useMemo: React.useMemo, useEffect: React.useEffect, useRef: React.useRef, figure: (f) => { figure = f } }
addEventListener('error', (e) => say({ type: 'error', message: e.message }))
addEventListener('message', (e) => {
  if (e.source !== parent) return
  if (e.data.type === 'props') { root ??= createRoot(document.getElementById('root'))
    if (!figure) return say({ type: 'error', message: 'the code never called Primer.figure' })
    root.render(html`<${Guard}><${figure.view} ...${e.data.props} setGuess=${(g) => say({ type: 'guess', guess: g })} /></${Guard}>`) }
  if (e.data.type === 'ping') say({ type: 'pong' })
})
new ResizeObserver(() => say({ type: 'size', height: document.documentElement.offsetHeight })).observe(document.documentElement)
addEventListener('load', () => say({ type: 'ready' }))
