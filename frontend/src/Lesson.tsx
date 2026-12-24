import { useEffect, useLayoutEffect, useMemo, useRef, useState, useSyncExternalStore, type CSSProperties, type RefObject, type KeyboardEvent, type ReactNode } from 'react'
import { Drawing, Home, homeOf, useStills, useTrials } from './figures'
import { ask, useAway, useIgnored, type Event, type Figure, type State, type Sure } from './link'
import { Recall, Terms, Words } from './Words'

/** In a narrow window there is no room beside the conversation, so figures sit inside it. */
const small = matchMedia('(max-width: 900px)')
const still = matchMedia('(prefers-reduced-motion: reduce)')
const useNarrow = () =>
  useSyncExternalStore(
    (tell) => (small.addEventListener('change', tell), () => small.removeEventListener('change', tell)),
    () => small.matches,
  )

type Sum = Extract<Event, { type: 'working' }>
type Stop = Extract<Event, { type: 'stop' }>

function Working({ sum }: { sum: Sum }) {
  return (
    <div className={sum.lines.length < 5 ? 'working few' : 'working'}>
      <h2>{sum.title}</h2>
      <dl>
        {[...sum.lines, sum.result].map(([value, words], i) => (
          <div key={i} className={i === sum.lines.length ? 'result' : undefined} style={{ '--turn': i } as CSSProperties}>
            <dt>
              <Words line>{value}</Words>
            </dt>
            <dd>
              <Words line>{words}</Words>
            </dd>
          </div>
        ))}
      </dl>
    </div>
  )
}

/** A figure with its title, a way back to the one it builds on, and a grade nobody has to give. */
function Panel({ fig, events }: { fig: Figure; events: Event[] }) {
  const from = events.find((e) => e.type === 'figure' && e.id === fig.like) as Figure | undefined
  const grade = events.findLast((e) => e.type === 'grade' && e.id === fig.id) as { helped: boolean } | undefined
  const open = events.some((e) => e.type === 'reveal' && e.id === fig.id)
  const mark = (helped: boolean) => void ask('/grade', { id: fig.id, helped }).catch(() => {})
  return (
    <div className="drawn">
      <h2>{fig.title}</h2>
      {fig.caption && (
        <div className="caption">
          <Words>{fig.caption}</Words>
        </div>
      )}
      <Drawing key={fig.id} fig={fig} open={open} />
      <div className="grade">
        {from && (
          <span className="from">
            <Words line>{`Builds on [${from.title.replace(/[[\]]/g, '')}](#${from.id})`}</Words>
          </span>
        )}
        <button type="button" aria-pressed={grade?.helped === true} onClick={() => mark(true)}>
          Helpful
        </button>
        <button type="button" aria-pressed={grade?.helped === false} onClick={() => mark(false)}>
          Not helpful
        </button>
      </div>
    </div>
  )
}

const noTerms = new Map<string, string>()

function Beat({ e, now, show, events }: { e: Event; now: boolean; show?: () => void; events: Event[] }) {
  const narrow = useNarrow()
  switch (e.type) {
    case 'say':
      return <Words>{e.text}</Words>
    case 'stop':
      return (
        <div className={now ? 'question now' : 'question'}>
          <Words>{e.prompt}</Words>
        </div>
      )
    case 'reply':
      return (
        <p className="reply">
          {e.text}
          {e.sure && <small>{e.sure === 'sure' ? 'You were sure' : 'You were guessing'}</small>}
        </p>
      )
    case 'figure':
    case 'working':
      return (
        <>
          {show && (
            <button type="button" className="recall" onClick={show}>
              Show “{e.title}”
            </button>
          )}
          {narrow && (
            <div className="inline" id={e.type === 'figure' ? `in-${e.id}` : undefined}>
              {e.type === 'figure' ? <Panel fig={e} events={events} /> : <Working sum={e} />}
            </div>
          )}
        </>
      )
    case 'term':
      return (
        <div className="term">
          <b>{e.term}</b>
          <Terms value={noTerms}>
            <Words>{e.meaning}</Words>
          </Terms>
        </div>
      )
    case 'recap':
      return (
        <div className="recap">
          <h2>What to keep</h2>
          <ul>
            {e.items.map((item, i) => (
              <li key={i}>
                <Words line>{item}</Words>
              </li>
            ))}
          </ul>
        </div>
      )
    default:
      return null
  }
}

function Path({ events }: { events: Event[] }) {
  const plan = events.findLast((e) => e.type === 'plan')
  if (!plan) return null
  const now = plan.parts.indexOf(plan.now)
  return (
    <ol className="path" aria-label="Lesson path">
      {plan.parts.map((part, i) => (
        <li key={part} className={i < now ? 'done' : undefined} aria-current={i === now ? 'step' : undefined}>
          {part}
        </li>
      ))}
    </ol>
  )
}

/** True while the question waiting for an answer is out of sight below. */
function useBelow(talk: RefObject<HTMLElement | null>, id?: string): boolean {
  const [below, set] = useState(false)
  useEffect(() => {
    set(false)
    const question = talk.current?.querySelector('.question.now')
    if (!question) return
    const watch = new IntersectionObserver(
      ([seen]) => set(!seen!.isIntersecting && seen!.boundingClientRect.top > seen!.rootBounds!.top),
      { root: talk.current, threshold: 0.5 },
    )
    watch.observe(question)
    return () => watch.disconnect()
  }, [id])
  return below
}

function Reply({ stop, off, problem, below, away, show }: { stop?: Stop; off: boolean; problem: ReactNode; below: boolean; away: boolean; show: () => void }) {
  const box = useRef<HTMLTextAreaElement>(null)
  const saving = useRef<ReturnType<typeof setTimeout>>(undefined)
  const before = useRef<string>(undefined)
  const [text, setText] = useState('')
  const [failed, setFailed] = useState('')
  const [sending, setSending] = useState(false)
  const [sure, setSure] = useState<Sure>()
  const id = stop?.id

  const keep = (words: string) => {
    clearTimeout(saving.current)
    if (id) saving.current = setTimeout(() => void ask('/draft', { id, text: words }).catch(() => {}), 300)
  }
  const type = (words: string) => {
    setText(words)
    keep(words)
  }

  // Each question starts with a clean box, except for words typed while Claude was still working.
  useEffect(() => {
    let early = text
    if (before.current && before.current !== id) setText((early = ''))
    before.current = id
    setSure(undefined)
    setSending(false)
    box.current?.focus({ preventScroll: true })
    if (!id) return
    if (early) return keep(early)
    let current = true
    void ask<{ text: string }>(`/draft?id=${id}`)
      .then((d) => current && setText((now) => now || d.text))
      .catch(() => {})
    return () => void (current = false)
  }, [id])

  useLayoutEffect(() => {
    if (!box.current) return
    box.current.style.height = 'auto'
    box.current.style.height = `${box.current.scrollHeight}px`
  }, [text])

  async function send(words: string, about?: Sure) {
    if (!id || sending || !words.trim()) return
    clearTimeout(saving.current)
    setSending(true)
    setFailed('')
    try {
      await ask('/reply', { id, text: words, sure: about })
    } catch (e) {
      setSending(false)
      setFailed(`${(e as Error).message} Your reply is still here.`)
    }
  }
  const onKey = (e: KeyboardEvent) => {
    if (e.key !== 'Enter' || e.shiftKey || e.nativeEvent.isComposing) return
    e.preventDefault()
    void send(text, sure)
  }
  const sidePath = () => {
    type(text || 'Can we take a side path into ')
    box.current?.focus()
  }

  return (
    <div className="answer">
      {below && (
        <button
          type="button"
          className="below"
          onClick={() => {
            show()
            box.current?.focus({ preventScroll: true })
          }}
        >
          Question below ↓
        </button>
      )}
      <p className="problem" role="alert">
        {failed || problem}
      </p>
      {away && !failed && !problem && (
        <p className="away" role="status">
          Claude has stepped away. Your answer will be saved. Then ask it to carry on in the terminal.
        </p>
      )}
      <form
        onSubmit={(e) => {
          e.preventDefault()
          void send(text, sure)
        }}
      >
        <textarea
          ref={box}
          rows={2}
          aria-label="Your reply"
          placeholder={id ? 'Type your answer' : 'You can start typing'}
          value={text}
          disabled={off}
          onChange={(e) => type(e.target.value)}
          onKeyDown={onKey}
        />
        <button className="main" disabled={off || !id || sending || !text.trim()}>
          Send
        </button>
      </form>
      <div className="asides">
        <button type="button" disabled={off || !id || sending} onClick={() => void send('Can I have a hint?')}>
          Give me a hint
        </button>
        <button type="button" disabled={off || !id || sending} onClick={() => void send('Can you explain it another way?')}>
          Explain it another way
        </button>
        <button type="button" disabled={off || !id || sending} onClick={sidePath}>
          Take a side path
        </button>
        <span className="sure" role="group" aria-label="How sure are you? You can skip this">
          {(['guessing', 'sure'] as const).map((s) => (
            <button key={s} type="button" disabled={off || !id || sending} aria-pressed={sure === s} onClick={() => setSure(sure === s ? undefined : s)}>
              {s === 'sure' ? 'I’m sure' : 'I’m guessing'}
            </button>
          ))}
        </span>
      </div>
    </div>
  )
}

export function Lesson({ state, home, read }: { state: State; home: () => void; read: (path: string) => void }) {
  const { events, gone } = state
  const talk = useRef<HTMLDivElement>(null)
  const finished = events.some((e) => e.type === 'end')
  const answered = new Set(events.flatMap((e) => (e.type === 'reply' ? [e.id] : [])))
  const stop = events.find((e): e is Stop => e.type === 'stop' && !answered.has(e.id))
  const figures = events.filter((e) => e.type === 'figure')
  useStills(figures, state)
  useTrials(state)
  const [chosen, choose] = useState<Sum | Figure>()
  const newest = events.findLast((e) => e.type === 'working' || e.type === 'figure')
  useEffect(() => choose(undefined), [newest])
  const shown = chosen ?? newest
  const ignored = useIgnored(state.unheard)
  const away = useAway(state, !!stop)
  const below = useBelow(talk, stop?.id)
  const count = events.length
  const terms = useMemo(() => new Map(events.flatMap((e) => (e.type === 'term' ? [[e.term.trim().toLowerCase(), e.meaning]] : []))), [count])
  const writing = events.findLast((e) => e.type !== 'grade' && e.type !== 'session')?.type === 'recap'
  const first = events[0]
  const article =
    first?.type === 'lesson' && first.domain !== 'review' ? `lessons/${state.folder.split('/lessons/').at(-1)}/README.md` : ''
  const thinking = !stop && !finished && !gone && !ignored

  // Read on from your own last words: a long answer starts at its beginning, not its end.
  useLayoutEffect(() => {
    const view = talk.current
    if (!view) return
    const mine = [...view.querySelectorAll<HTMLElement>('.reply')].at(-1)
    view.scrollTop = mine ? mine.offsetTop - 20 : view.scrollHeight
  }, [events.filter((e) => e.type !== 'grade').length, ignored])

  const recall = (id: string) => {
    choose(figures.find((f) => f.id === id))
    document.getElementById(`in-${id}`)?.scrollIntoView({ block: 'start' }) // only laid out in a narrow window
  }

  const narrow = useNarrow()
  return (
    <Home value={homeOf(state.frames, state.rel)}>
    <Recall value={recall}>
    <Terms value={terms}>
      <main className={shown ? 'lesson beside' : 'lesson'}>
        {shown && !narrow && (
          <section className="figure" aria-label="Figure">
            {shown !== newest && (
              <button type="button" className="back" onClick={() => choose(undefined)}>
                Back to “{newest?.title}”
              </button>
            )}
            {shown.type === 'figure' ? <Panel key={shown.id} fig={shown} events={events} /> : <Working key={events.indexOf(shown)} sum={shown} />}
          </section>
        )}
        <section className="side" aria-label="Lesson">
          <div className="talk" ref={talk} role="log" tabIndex={0}>
            <div className="beats">
              {events.map((e, i) => (
                <Beat
                  key={i}
                  e={e}
                  now={e === stop}
                  events={events}
                  show={(e.type === 'working' || e.type === 'figure') && e !== shown ? () => choose(e) : undefined}
                />
              ))}
              {thinking && (
                <p className="thinking">
                  {writing && article ? 'Claude is writing your article. You can leave it to finish' : 'Claude is working'}
                  <i />
                  <i />
                  <i />
                </p>
              )}
            </div>
          </div>
          {finished ? (
            <div className="answer">
              <p>
                Lesson finished.{' '}
                {article && (
                  <button className="main" onClick={() => read(article)}>
                    Read your article
                  </button>
                )}{' '}
                <button className={article ? 'back' : 'main'} onClick={home}>
                  See your lessons
                </button>
              </p>
            </div>
          ) : (
            <Reply
              stop={stop}
              off={!!gone || writing}
              below={below}
              away={away}
              show={() => talk.current?.querySelector('.question.now')?.scrollIntoView({ block: 'end', behavior: still.matches ? 'auto' : 'smooth' })}
              problem={gone || (ignored && 'Your reply is saved, but Claude isn’t listening. In the terminal, ask it to carry on.')}
            />
          )}
        </section>
      </main>
    </Terms>
    </Recall>
    </Home>
  )
}

export { Path }
