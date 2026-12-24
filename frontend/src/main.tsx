import '@fontsource-variable/atkinson-hyperlegible-next'
import '@fontsource-variable/bricolage-grotesque/opsz.css'
import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { Front } from './Front'
import { Lesson, Path } from './Lesson'
import { useLesson } from './link'
import './style.css'

function Page() {
  const state = useLesson()
  const [home, setHome] = useState(false)
  useEffect(() => setHome(false), [state.folder])
  const first = state.events[0]
  const title = first?.type === 'lesson' ? first.title : ''
  const inLesson = !!title && !home
  useEffect(() => {
    document.title = inLesson ? title : 'Primer'
  }, [inLesson, title])
  return (
    <div className={inLesson ? 'page fixed' : 'page'}>
      <header>
        <button className="name" onClick={() => setHome(true)} disabled={!inLesson} title="Your lessons">
          Primer
        </button>
        {inLesson && <h1>{title}</h1>}
        {inLesson && <Path events={state.events} />}
        {title && home && (
          <button className="back" onClick={() => setHome(false)}>
            Back to {title}
          </button>
        )}
        <p className={state.link === 'lost' || !state.sync.ok ? 'saved bad' : 'saved'} role="status">
          {state.link === 'lost' ? 'Disconnected. Your lesson is saved. Run /primer resume.' : state.sync.text}
        </p>
      </header>
      {state.link === 'connecting' ? null : inLesson ? (
        <Lesson key={state.folder} state={state} home={() => setHome(true)} />
      ) : (
        <Front state={state} resume={() => setHome(false)} />
      )}
    </div>
  )
}

createRoot(document.getElementById('page')!).render(<Page />)
