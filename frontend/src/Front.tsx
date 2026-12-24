import { useEffect, useRef, useState } from 'react'
import { ask, useAway, useIgnored, type Figure, type Front as Lists, type State } from './link'
import { Home, homeOf } from './figures'
import { Article } from './Words'

/** rpg and sql are initials; bass and docker are words. */
const subject = (domain: string) => (domain.length < 4 ? domain.toUpperCase() : domain.replaceAll('-', ' '))

function when(at: string): string {
  const day = (d: Date) => new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime()
  const days = Math.round((day(new Date()) - day(new Date(at))) / 86_400_000)
  if (days <= 0) return 'today'
  if (days === 1) return 'yesterday'
  if (days < 7) return `${days} days ago`
  return new Date(at).toLocaleDateString(undefined, { day: 'numeric', month: 'long', year: 'numeric' })
}

export function Reader({ path, frames, close }: { path: string; frames: string; close: () => void }) {
  const [got, set] = useState<{ text: string; figures: Record<string, Figure>; rel: string }>()
  const [problem, setProblem] = useState('')
  useEffect(() => {
    scrollTo(0, 0)
    ask<NonNullable<typeof got>>(`/article?path=${encodeURIComponent(path)}`).then(set, (e: Error) => setProblem(e.message))
  }, [path])
  return (
    <main className="reader">
      <button className="back" onClick={close}>
        Back to your lessons
      </button>
      <article>{problem || (got && (
        <Home value={homeOf(frames, got.rel)}>
          <Article text={got.text} figures={got.figures} />
        </Home>
      ))}</article>
    </main>
  )
}

export function Front({ state, resume, read }: { state: State; resume: () => void; read: (path: string) => void }) {
  const [lists, setLists] = useState<Lists>()
  const [topic, setTopic] = useState('')
  const [picked, setPicked] = useState('')
  const [problem, setProblem] = useState('')
  const box = useRef<HTMLTextAreaElement>(null)
  const ignored = useIgnored(state.unheard)
  const away = useAway(state, !state.folder && !state.unheard)

  useEffect(() => {
    ask<Lists>('/front').then(setLists, (e: Error) => setProblem(e.message))
  }, [state.sync, state.folder])
  useEffect(() => {
    if (state.trouble) setPicked('')
  }, [state.trouble])

  async function pick(what: string, body: object) {
    setProblem('')
    setPicked(what)
    try {
      await ask('/pick', body)
    } catch (e) {
      setPicked('')
      setProblem((e as Error).message)
    }
  }
  const start = () => topic.trim() && void pick(topic.trim(), { kind: 'new', text: topic })

  if (picked)
    return (
      <main className="getting">
        <h2>{ignored ? 'Claude isn’t listening yet' : 'Getting your lesson ready'}</h2>
        <p>{picked}</p>
        <p role="status">
          {ignored
            ? 'Your choice is saved. In the terminal, ask Claude to carry on.'
            : 'Claude is reading up. This can take a minute or two.'}
        </p>
        <button className="back" onClick={() => setPicked('')}>
          Choose something else
        </button>
      </main>
    )

  const [latest, ...others] = lists?.unfinished ?? []
  const go = (l: Lists['unfinished'][number]) =>
    l.here ? resume() : void pick(l.title, { kind: 'lesson', folder: l.folder })
  return (
    <main className="front">
      <p className="problem" role="alert">
        {problem || state.trouble}
      </p>
      <div className="top">
        {latest && (
          <section className="carry" aria-labelledby="carry">
            <p className="meta">
              {subject(latest.domain)}, {when(latest.at)}
            </p>
            <h2 id="carry">{latest.title}</h2>
            {latest.said && <blockquote>{latest.said}</blockquote>}
            <button className="main" onClick={() => go(latest)}>
              Carry on
            </button>
          </section>
        )}
        <section className="start" aria-labelledby="start">
          <h2 id="start">Learn something new</h2>
          {away && <p className="away">Claude has stepped away. You can still choose. Then ask it to carry on in the terminal.</p>}
          <form
            onSubmit={(e) => {
              e.preventDefault()
              start()
            }}
          >
            <textarea
              ref={box}
              rows={3}
              maxLength={2000}
              aria-labelledby="start"
              placeholder="A topic, a question, or something you want to be able to do"
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              onKeyDown={(e) => {
                if (e.key !== 'Enter' || e.shiftKey || e.nativeEvent.isComposing) return
                e.preventDefault()
                start()
              }}
            />
            <button className="main" disabled={!topic.trim()}>
              Start
            </button>
          </form>
          {!!lists?.due && (
            <p className="due">
              <strong>{lists.due}</strong>
              <span>{lists.due === 1 ? 'question is' : 'questions are'} ready to review</span>
              <button onClick={() => void pick('A quick review', { kind: 'review' })}>Review now</button>
            </p>
          )}
        </section>
      </div>
      {!!others.length && (
        <section aria-labelledby="others">
          <h2 id="others">Also unfinished</h2>
          <ul className="rows">
            {others.map((l) => (
              <li key={l.folder}>
                <button onClick={() => go(l)}>
                  <b>{l.title}</b>
                  <span>
                    {subject(l.domain)}, {when(l.at)}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
      <section aria-labelledby="past">
        <h2 id="past">Your articles</h2>
        {lists && !lists.articles.length && <p className="meta">Each lesson you finish leaves an article here to reread.</p>}
        <ul className="rows">
          {lists?.articles.map((a) => (
            <li key={a.path}>
              <button onClick={() => read(a.path)}>
                <b>{a.title}</b>
                <span>
                  {subject(a.domain)}, {when(`${a.date}T12:00`)}, {a.minutes} min read
                </span>
              </button>
            </li>
          ))}
        </ul>
      </section>
      {!!lists?.unreadable && (
        <p className="meta">
          {lists.unreadable} saved {lists.unreadable === 1 ? 'lesson' : 'lessons'} could not be read. Ask Claude to run
          primer’s list to see which.
        </p>
      )}
    </main>
  )
}
