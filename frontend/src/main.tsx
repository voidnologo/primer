import '@fontsource-variable/atkinson-hyperlegible-next'
import '@fontsource-variable/bricolage-grotesque/opsz.css'
import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { Front, Reader } from './Front'
import { Lesson, Path } from './Lesson'
import { useLesson, type Link } from './link'
import { look } from './figures'
import { wear } from './figures/ink'
import { ask } from './link'
import './style.css'

wear(look())

/** Night or day. Kept by the server, since the page's address changes every time it starts. */
function Look({ changed }: { changed: () => void }) {
  const day = look() === 'day'
  const change = () => {
    const next = day ? 'night' : 'day'
    document.documentElement.dataset.look = next
    wear(next)
    changed()
    void ask('/look', { look: next }).catch(() => {})
  }
  return (
    <button className="look" onClick={change} aria-label={day ? 'Use the dark look' : 'Use the light look'} title={day ? 'Dark look' : 'Light look'}>
      <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
        {day ? (
          <path d="M20 14.5A8.5 8.5 0 1 1 9.5 4a7 7 0 0 0 10.5 10.5z" strokeLinejoin="round" />
        ) : (
          <>
            <circle cx="12" cy="12" r="4.2" />
            <path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4" />
          </>
        )}
      </svg>
    </button>
  )
}

const trouble: Partial<Record<Link, string>> = {
  retrying: 'Connection dropped. Reconnecting…',
  stopped: 'Can’t reach Primer. Anything you sent is saved. In the terminal, run /primer resume. This page should reconnect by itself.',
  blocked: 'Primer is running, but this browser keeps dropping the connection. Still trying. If it doesn’t clear, turn off ad blocking for this page.',
  refused: 'This link is out of date. Open the newest one from the terminal.',
}

function Page() {
  const [, redraw] = useState(0)
  const state = useLesson()
  const [home, setHome] = useState(false)
  const [reading, read] = useState('')
  useEffect(() => {
    setHome(false)
    read('')
  }, [state.folder])
  const problem = trouble[state.link]
  const first = state.events[0]
  const title = first?.type === 'lesson' ? first.title : ''
  const inLesson = !!title && !home && !reading
  useEffect(() => {
    document.title = inLesson ? title : 'Primer'
  }, [inLesson, title])
  return (
    <div className={inLesson ? 'page fixed' : 'page'}>
      <header>
        <button className="name" onClick={() => (setHome(true), read(''))} disabled={!inLesson && !reading} title="Your lessons">
          Primer
        </button>
        {inLesson && <h1>{title}</h1>}
        {inLesson && <Path events={state.events} />}
        {title && !inLesson && (
          <button className="back" onClick={() => (setHome(false), read(''))}>
            Back to {title}
          </button>
        )}
        <p className={problem || !state.sync.ok ? 'saved bad' : 'saved'} role="status">
          {problem ?? (state.frames && state.sync.text)}
        </p>
        <Look changed={() => redraw((n) => n + 1)} />
      </header>
      {!state.frames ? null : reading ? (
        <Reader path={reading} frames={state.frames} close={() => (setHome(true), read(''))} />
      ) : inLesson ? (
        <Lesson key={state.folder} state={state} home={() => setHome(true)} read={read} />
      ) : (
        <Front state={state} resume={() => setHome(false)} read={read} />
      )}
    </div>
  )
}

createRoot(document.getElementById('page')!).render(<Page />)
