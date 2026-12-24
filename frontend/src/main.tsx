import { StrictMode, useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { registry } from './figures'
import { known, read, type Event, type Figure } from './lesson'
import { Stills } from './snapshot'
import './style.css'

/** Text roles. The tutor marks what words mean; the page decides how that looks.
 *  **key term**   [words](root) = the part of the figure drawn in that color */
function Rich({ t }: { t: string }) {
  return t.split(/(\*\*.+?\*\*|\[.+?\]\(\w+\))/).map((part, i) => {
    const tie = part.match(/^\[(.+?)\]\((root|other|crust|mantle)\)$/)
    if (tie)
      return (
        <span key={i} className={`tie ${tie[2]}`}>
          {tie[1]}
        </span>
      )
    if (part.startsWith('**') && part.length > 4) return <strong key={i}>{part.slice(2, -2)}</strong>
    return part
  })
}

function Drawing({
  figure,
  guess,
  setGuess,
  open,
}: {
  figure: Figure
  guess: unknown
  setGuess?: (g: unknown) => void
  open: boolean
}) {
  if (!known(figure.spec)) return <p className="wait">This figure needs a newer version of primer.</p>
  const View = registry[figure.spec.type].view
  return (
    <View
      spec={figure.spec}
      blank={figure.blank}
      guess={guess}
      locked={!open}
      setGuess={setGuess ?? (() => {})}
    />
  )
}

/** One beat of the conversation. Figures are placed by the caller, since each layout differs. */
function Beat({ e }: { e: Event }) {
  switch (e.type) {
    case 'say':
      return (
        <p className="say">
          <Rich t={e.text} />
        </p>
      )
    case 'ask':
      return (
        <p className="ask">
          <Rich t={e.prompt} />
        </p>
      )
    case 'answer':
      return <p className="me">{e.text}</p>
    case 'working':
      return (
        <div className="work">
          <h3>{e.title}</h3>
          {e.lines.map(([n, words], i) => (
            <p key={i}>
              <b>{n}</b>
              <span>
                <Rich t={words} />
              </span>
            </p>
          ))}
          <p className="sum">
            <b>{e.result[0]}</b>
            <span>
              <Rich t={e.result[1]} />
            </span>
          </p>
        </div>
      )
    case 'recap':
      return (
        <div className="end">
          <b>What to keep</b>
          <ul>
            {e.items.map((t) => (
              <li key={t}>
                <Rich t={t} />
              </li>
            ))}
          </ul>
        </div>
      )
    default:
      return null
  }
}

/** A saved lesson: one column, every figure in the place it was taught, nothing to connect to. */
function Review({ events }: { events: Event[] }) {
  const { title, figures, open, finished } = read(events)
  const began = events[0]?.type === 'lesson' && events[0].at ? new Date(events[0].at) : null
  useEffect(() => {
    document.title = title
  }, [title])
  return (
    <main className="doc">
      <header>
        <h1>{title}</h1>
        <p className="wait">
          {began?.toLocaleDateString(undefined, { dateStyle: 'long' })}
          {!finished && ' Not finished. Pick it up with /primer resume.'}
        </p>
      </header>
      {events.map((e, i) =>
        e.type === 'show_figure' ? (
          <section key={i} className="inline">
            <Drawing figure={figures[e.spec.id]} guess={figures[e.spec.id].guess} open={false} />
          </section>
        ) : (
          <Beat key={i} e={e} />
        ),
      )}
      {open && <p className="wait">This question was still open.</p>}
    </main>
  )
}

const draftKey = (title: string, ask: string) => `primer-draft:${title}:${ask}`
const keep = (key: string, value: string) => {
  try {
    value ? localStorage.setItem(key, value) : localStorage.removeItem(key)
  } catch {
    /* private window: the draft is just not kept */
  }
}
const kept = (key: string) => {
  try {
    return localStorage.getItem(key) ?? ''
  } catch {
    return ''
  }
}

type Link = 'connecting' | 'on' | 'lost'

function Live() {
  const [events, setEvents] = useState<Event[]>([])
  const [link, setLink] = useState<Link>('connecting')
  const [picked, setPicked] = useState('')
  const [guess, setGuess] = useState<unknown>(null)
  const [text, setText] = useState('')
  const [sending, setSending] = useState(false)
  const [problem, setProblem] = useState('')
  const [away, setAway] = useState(false)
  const log = useRef<HTMLDivElement>(null)
  const token = useRef(location.hash.slice(1)).current

  useEffect(() => {
    const source = new EventSource(`/events?t=${encodeURIComponent(token)}`)
    source.onmessage = (m) => {
      const e = JSON.parse(m.data)
      setLink('on')
      setEvents((all) => (e.type === 'restart' ? e.events : [...all, e]))
    }
    source.onerror = () => setLink('lost') // the browser retries by itself; `restart` catches us up
    return () => source.close()
  }, [token])

  const { title, figures, open, latest, finished } = read(events)
  const askId = open?.id ?? ''
  useEffect(() => {
    document.title = title
  }, [title])
  useEffect(() => {
    setPicked(latest)
  }, [latest, events.length])
  useEffect(() => {
    setGuess(null)
    setProblem('')
    setText(askId ? kept(draftKey(title, askId)) : '')
  }, [askId, title])
  // Follow the conversation, unless the reader has scrolled back.
  useEffect(() => {
    if (!away) log.current?.scrollTo({ top: log.current.scrollHeight })
  }, [events, away, link])

  const shown = figures[picked]
  const inFigure = open?.kind === 'predict' && open.figure ? figures[open.figure] : null
  const reads = inFigure && registry[inFigure.spec.type]
  const answer = inFigure ? (guess === null ? '' : reads!.read(guess, inFigure.spec)) : text.trim()

  // Refused or offline, a picture is only late: the bridge lists what is missing at the end.
  async function savePicture(id: string, svg: string, table: string[][] | null) {
    await fetch('/picture', {
      method: 'POST',
      headers: { 'content-type': 'application/json', 'x-primer-token': token },
      body: JSON.stringify({ id, svg, table }),
    })
  }

  async function send() {
    if (!open || !answer || sending) return
    setSending(true)
    setProblem('')
    try {
      const reply = await fetch('/answer', {
        method: 'POST',
        headers: { 'content-type': 'application/json', 'x-primer-token': token },
        body: JSON.stringify({ id: open.id, text: answer, ...(inFigure ? { guess } : {}) }),
      })
      if (!reply.ok) throw new Error((await reply.json()).error)
      keep(draftKey(title, open.id), '') // saved by the bridge, which now echoes it to the page
      setAway(false)
    } catch (e) {
      setProblem(
        e instanceof TypeError
          ? 'Not sent: the lesson page has stopped. Your answer is still here.'
          : `Not saved: ${(e as Error).message}`,
      )
    }
    setSending(false)
  }

  return (
    <main className="app">
      <header className="top">
        <h1>{title}</h1>
        <p role="status">
          {link === 'lost'
            ? 'Disconnected. Everything so far is saved. Ask Claude to resume the lesson.'
            : link === 'on'
              ? 'Saved as you go'
              : 'Connecting…'}
        </p>
      </header>
      {link === 'on' && <Stills figures={figures} save={savePicture} />}
      <section className="stage" aria-label="Figure">
        {shown && (
          <Drawing
            key={picked}
            figure={shown}
            guess={open?.figure === picked && inFigure ? guess : shown.guess}
            setGuess={setGuess}
            open={!!inFigure && open?.figure === picked && !sending}
          />
        )}
      </section>
      <section className="side" aria-label="Conversation">
        <div
          className="log"
          ref={log}
          role="log"
          tabIndex={0}
          onScroll={() => {
            const l = log.current!
            setAway(l.scrollHeight - l.scrollTop - l.clientHeight > 80)
          }}
        >
          {events.map((e, i) =>
            e.type === 'show_figure' ? (
              <button
                key={i}
                className="ref"
                aria-pressed={picked === e.spec.id}
                onClick={() => setPicked(e.spec.id)}
              >
                Figure: {e.spec.title}
              </button>
            ) : (
              <Beat key={i} e={e} />
            ),
          )}
          {!open && !finished && link === 'on' && <p className="wait">Thinking…</p>}
        </div>
        {away && (
          <button className="jump" onClick={() => setAway(false)}>
            Latest
          </button>
        )}
        <form
          className="box"
          onSubmit={(e) => {
            e.preventDefault()
            void send()
          }}
        >
          {problem && (
            <p className="problem" role="alert">
              {problem}
            </p>
          )}
          {inFigure ? (
            <>
              <span className="grow">{answer || reads!.hint}</span>
              <button className="go" disabled={!answer || sending}>
                Lock in my guess
              </button>
            </>
          ) : (
            <>
              <textarea
                id="reply"
                aria-label="Your answer"
                rows={1}
                value={text}
                disabled={!open}
                placeholder={finished ? 'Lesson finished' : open ? 'Type your answer' : ''}
                onChange={(e) => {
                  setText(e.target.value)
                  if (open) keep(draftKey(title, open.id), e.target.value)
                }}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
                    e.preventDefault()
                    void send()
                  }
                }}
              />
              <button className="go" disabled={!open || !answer || sending}>
                Send
              </button>
            </>
          )}
        </form>
      </section>
    </main>
  )
}

const saved = JSON.parse(document.getElementById('lesson')!.textContent!) as Event[] | null
createRoot(document.getElementById('root')!).render(
  <StrictMode>{__LIVE__ ? <Live /> : <Review events={saved ?? []} />}</StrictMode>,
)
