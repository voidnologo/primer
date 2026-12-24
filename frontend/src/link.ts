/** The connection to the lesson server, and the shapes it sends. */
import { useEffect, useState } from 'react'

export type Pair = [string, string]
export type Actor = { name: string; side: 0 | 1; score?: number; does?: [string, number][]; note?: string }
export type Odds = {
  kind: 'dice-odds'
  dice: number
  sides?: number
  hit?: number
  need?: number
  was?: number
  again?: string
  hide?: number[]
}
export type Turns = {
  kind: 'turn-order'
  who: Actor[]
  sides: Pair
  now: string
  round?: number
  points?: number
  die?: number
  hide?: string[]
}
export type ModelDraw = {
  kind: 'model'
  parts: { name: string; tone?: 'plain' | 'now' | 'good' | 'bad'; apart?: [number, number, number] }[]
  unit?: string
  layers?: number
  overhang?: number
  turn?: [number, number]
  hide?: string[]
}
/** Solids as the server built them: convex pieces, each face's corners counterclockwise from outside. */
export type Solid = {
  faces: { part: number; piece: number; at: [number, number, number][]; hidden?: true; hangs?: true }[]
  low: [number, number, number]
  high: [number, number, number]
}
export type Custom = { kind: 'custom'; says: string; data?: object }
export type Boxes = {
  kind: 'boxes'
  rows: { id: string; label: string; note?: string; tone?: 'plain' | 'now' | 'good' | 'bad' }[][]
  arrows: { from: string; to: string; label?: string; dashed?: boolean }[]
  trace?: string[]
  hide?: string[]
}
export type Place = { name: string; side: 0 | 1; at: [number, number] }
export type MapDraw = {
  kind: 'map'
  grid: string[]
  people: Place[]
  sides?: Pair
  zones?: { name: string; box: [number, number, number, number] }[]
  sight?: string
  hide?: string[]
}
export type Fretboard = {
  kind: 'fretboard'
  notes: { string: number; fret: number; label?: string; tone?: 'root' | 'note' | 'other' }[]
  strings?: string[]
  frets?: [number, number]
  find?: string
}
export type Notation = {
  kind: 'notation'
  strings?: string[]
  time?: [number, number]
  clef?: 'bass' | 'treble'
  show?: 'staff' | 'tab' | 'both'
  hide?: number[]
}
/** `table` holds the figure's numbers, worked out by the server: the page never works out its own. */
export type Figure = {
  type: 'figure'
  id: string
  title: string
  caption?: string
  like?: string
  draw: Custom | ModelDraw | Odds | Turns | Boxes | MapDraw | Fretboard | Notation
  table: (string | number)[][]
  /** Whatever else the server worked out for this kind of figure. */
  extra?: unknown
}
export type Event = { at?: string } & (
  | { type: 'lesson'; title: string; domain: string }
  | { type: 'say'; text: string }
  | { type: 'working'; title: string; lines: Pair[]; result: Pair }
  | { type: 'stop'; id: string; prompt: string }
  | { type: 'reply'; id: string; text: string }
  | { type: 'recap'; items: string[] }
  | { type: 'plan'; parts: string[]; now: string }
  | Figure
  | { type: 'reveal'; id: string }
  | { type: 'term'; term: string; meaning: string }
  | { type: 'grade'; id: string; helped: boolean }
  | { type: 'session' }
  | { type: 'end' }
)
type Sync = { ok: boolean; text: string }
type Message =
  | Event
  | { type: 'try'; id: string; data: object; n: string }
  | { type: 'restart'; frames: string; rel: string; events: Event[]; gone: string; sync: Sync; unheard: boolean; folder: string; stills: string[] }
  | ({ type: 'sync' } & Sync)
  | { type: 'heard'; yes: boolean }
  | { type: 'trouble'; text: string }

export type State = {
  /** Where custom figures are served from, and which lesson folder is open. */
  frames: string
  rel: string
  trying?: { id: string; data: object; n: string }
  link: 'connecting' | 'on' | 'lost'
  events: Event[]
  /** Why this lesson can no longer be written here, or empty. */
  gone: string
  sync: Sync
  /** The learner said or picked something and no Claude session has collected it. */
  unheard: boolean
  /** The open lesson, or empty on the front page. */
  folder: string
  /** Figures whose still picture is already on disk. */
  stills: string[]
  /** Why the last pick could not be opened, or empty. */
  trouble: string
}

export type Front = {
  unfinished: { title: string; domain: string; at: string; said: string; folder: string; here: boolean }[]
  articles: { title: string; domain: string; date: string; path: string; minutes: number }[]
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
      return { link: 'on', trouble: '', frames: m.frames, rel: m.rel, events: m.events, gone: m.gone, sync: m.sync, unheard: m.unheard, folder: m.folder, stills: m.stills }
    case 'sync':
      return { ...s, sync: m }
    case 'heard':
      return { ...s, unheard: !m.yes }
    case 'try':
      return { ...s, trying: m }
    case 'trouble':
      return { ...s, trouble: m.text }
    default:
      return { ...s, events: [...s.events, m] }
  }
}

export function useLesson(): State {
  const [state, set] = useState<State>({
    link: 'connecting',
    frames: '',
    rel: '',
    events: [],
    gone: '',
    sync: { ok: true, text: '' },
    unheard: false,
    folder: '',
    stills: [],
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
