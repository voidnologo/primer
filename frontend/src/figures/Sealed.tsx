import { useEffect, useRef, useState } from 'react'
import { look } from '.'

/** Custom figures: code a Claude helper wrote, running at another address with no way out. All that
 *  crosses is plain messages, and nothing in one is trusted. */
type Said = { primer: 1; type: 'ready' | 'pong' } | { primer: 1; type: 'size'; wide: number; tall: number } | { primer: 1; type: 'still'; svg: string } | { primer: 1; type: 'error'; message: string }

/** A name no other figure has used, so the browser keeps this one in a process of its own. */
const apart = (src: string) => src.replace('*', `f${crypto.randomUUID().replaceAll('-', '')}`)
const number = (n: unknown, low: number, high: number) => Math.min(high, Math.max(low, Number(n) || low))

function listen(frame: HTMLIFrameElement, hear: (m: Said, say: (m: object) => void) => void): () => void {
  const say = (m: object) => frame.contentWindow?.postMessage({ primer: 1, ...m }, '*')
  const on = (e: MessageEvent) => e.source === frame.contentWindow && e.data?.primer === 1 && hear(e.data, say)
  addEventListener('message', on)
  return () => removeEventListener('message', on)
}

/** Draws it once where nobody can see, and gives back the still. */
export function tryOut(src: string, data: object): Promise<string> {
  const frame = document.createElement('iframe')
  frame.setAttribute('sandbox', 'allow-scripts')
  frame.style.cssText = 'position:fixed;left:-2000px;width:700px;height:600px;border:0'
  frame.src = apart(src)
  return new Promise<string>((done, fail) => {
    const stop = listen(frame, (m, say) => {
      if (m.type === 'ready') say({ type: 'draw', look: 'night', data, still: true, open: true })
      if (m.type === 'size') say({ type: 'still' })
      if (m.type === 'still') finish(() => done(String(m.svg)))
      if (m.type === 'error') finish(() => fail(Error(String(m.message))))
    })
    const late = setTimeout(() => finish(() => fail(Error('it did not finish drawing within 8 seconds. Look for a loop that never ends'))), 8000)
    const finish = (then: () => void) => {
      clearTimeout(late)
      stop()
      frame.remove()
      then()
    }
    document.body.append(frame)
  })
}

export function Sealed({ src, data, open, says }: { src: string; data: object; open: boolean; says: string }) {
  const frame = useRef<HTMLIFrameElement>(null)
  const [address, setAddress] = useState(() => apart(src))
  const [shape, setShape] = useState([700, 460])
  const [broken, setBroken] = useState('')
  const draw = useRef({ data, open })
  draw.current = { data, open }

  useEffect(() => {
    const it = frame.current
    if (!it || broken) return
    let waiting = 0
    const stop = listen(it, (m, say) => {
      waiting = 0
      if (m.type === 'ready') say({ type: 'draw', still: false, look: look(), ...draw.current })
      if (m.type === 'size') setShape([number(m.wide, 200, 2000), number(m.tall, 100, 2000)])
      if (m.type === 'error') setBroken('This figure ran into a problem.')
    })
    const pulse = setInterval(() => {
      if (document.hidden) return
      if (++waiting > 4) setBroken('This figure stopped answering, so Primer closed it.')
      else it.contentWindow?.postMessage({ primer: 1, type: 'ping' }, '*')
    }, 2000)
    return () => {
      stop()
      clearInterval(pulse)
    }
  }, [address, broken])
  useEffect(() => frame.current?.contentWindow?.postMessage({ primer: 1, type: 'draw', still: false, look: look(), data, open }, '*'), [open, look()])

  if (broken)
    return (
      <div className="broken">
        <p>{broken}</p>
        <p>It showed: {says}</p>
        <button type="button" className="back" onClick={() => (setAddress(apart(src)), setBroken(''))}>
          Try it again
        </button>
      </div>
    )
  return <iframe ref={frame} className="sealed" title={says} sandbox="allow-scripts" src={address} style={{ aspectRatio: shape.join('/') }} />
}
