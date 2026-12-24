/** The connection to the lesson server, and the shapes it sends. */
import { useEffect, useState } from 'react'

export type Pair = [string, string]
export type Event = { at?: string } & (
  | { type: 'lesson'; title: string; domain: string }
  | { type: 'say'; text: string }
  | { type: 'working'; title: string; lines: Pair[]; result: Pair }
  | { type: 'stop'; id: string; prompt: string }
  | { type: 'reply'; id: string; text: string }
  | { type: 'recap'; items: string[] }
  | { type: 'plan'; parts: string[]; now: string }
  | { type: 'session' }
  | { type: 'end' }
)
type Sync = { ok: boolean; text: string }
type Message =
  | Event
  | { type: 'restart'; events: Event[]; gone: string; sync: Sync; unheard: boolean; folder: string }
  | ({ type: 'sync' } & Sync)
  | { type: 'heard'; yes: boolean }
  | { type: 'trouble'; text: string }

export type State = {
  link: 'connecting' | 'on' | 'lost'
  events: Event[]
  /** Why this lesson can no longer be written here, or empty. */
  gone: string
  sync: Sync
  /** The learner said or picked something and no Claude session has collected it. */
  unheard: boolean
  /** The open lesson, or empty on the front page. */
  folder: string
  /** Why the last pick could not be opened, or empty. */
  trouble: string
}

export type Front = {
  unfinished: { title: string; domain: string; at: string; said: string; folder: string; here: boolean }[]
  articles: { title: string; domain: string; date: string; path: string }[]
  due: number
  unreadable: number
}

const token = location.hash.slice(1)

export async function ask<T>(path: string, body?: object): Promise<T> {
  let got: Response
  try {
    got = await fetch(path, {
      method: body ? 'POST' : 'GET',
      body: body && JSON.stringify(body),
      headers: { 'x-primer-token': token },
    })
  } catch {
    throw Error('Primer has stopped on this computer. Run /primer to start it again.')
  }
  const answer = await got.json()
  if (!got.ok) throw Error(answer.error)
  return answer
}

function next(s: State, m: Message): State {
  switch (m.type) {
    case 'restart':
      return { link: 'on', trouble: '', events: m.events, gone: m.gone, sync: m.sync, unheard: m.unheard, folder: m.folder }
    case 'sync':
      return { ...s, sync: m }
    case 'heard':
      return { ...s, unheard: !m.yes }
    case 'trouble':
      return { ...s, trouble: m.text }
    default:
      return { ...s, events: [...s.events, m] }
  }
}

export function useLesson(): State {
  const [state, set] = useState<State>({
    link: 'connecting',
    events: [],
    gone: '',
    sync: { ok: true, text: '' },
    unheard: false,
    folder: '',
    trouble: '',
  })
  useEffect(() => {
    const source = new EventSource('/events?t=' + encodeURIComponent(token))
    source.onmessage = (m) => set((s) => next(s, JSON.parse(m.data)))
    source.onerror = () => set((s) => ({ ...s, link: 'lost' }))
    return () => source.close()
  }, [])
  return state
}

/** True once something has gone uncollected long enough that Claude is clearly not listening. */
export function useIgnored(unheard: boolean): boolean {
  const [ignored, set] = useState(false)
  useEffect(() => {
    set(false)
    if (!unheard) return
    const timer = setTimeout(set, 8000, true)
    return () => clearTimeout(timer)
  }, [unheard])
  return ignored
}
