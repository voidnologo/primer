import { registry, type Spec } from './figures'

/** What the bridge sends. `tools/primer_present.py` owns this vocabulary and checks it. */
export type Event =
  | { type: 'lesson'; title: string; at?: string }
  | { type: 'say'; text: string }
  | { type: 'working'; title: string; lines: [string, string][]; result: [string, string] }
  | { type: 'show_figure'; spec: Spec; blank?: boolean }
  | { type: 'ask'; id: string; kind: 'predict' | 'explain' | 'recall'; prompt: string; figure?: string }
  | { type: 'answer'; id: string; text: string; guess?: unknown }
  | { type: 'reveal'; figure: string; held: object }
  | { type: 'recap'; items: string[] }

export type Ask = Extract<Event, { type: 'ask' }>
export type Figure = { spec: Spec; blank: boolean; guess: unknown }

/** Everything on screen is derived from the event list, so a reload, a resumed lesson and a
 *  saved one all draw the same thing. */
export function read(events: Event[]) {
  const figures: Record<string, Figure> = {}
  let title = 'Primer'
  let open: Ask | null = null
  let latest = ''
  const asks: Record<string, Ask> = {}
  for (const e of events) {
    if (e.type === 'lesson') title = e.title
    if (e.type === 'show_figure') {
      figures[e.spec.id] = { spec: e.spec, blank: !!e.blank, guess: null }
      latest = e.spec.id
    }
    if (e.type === 'ask') {
      asks[e.id] = open = e
      if (e.figure) latest = e.figure
    }
    if (e.type === 'answer') {
      open = null
      const on = asks[e.id]?.figure
      if (on && e.guess !== undefined) figures[on].guess = e.guess
    }
    if (e.type === 'reveal') {
      const f = figures[e.figure]
      figures[e.figure] = { ...f, blank: false, spec: { ...f.spec, ...e.held } as Spec }
      latest = e.figure
    }
  }
  const last = events.at(-1)?.type
  return { title, figures, open, latest, finished: last === 'recap' }
}

export const known = (spec: Spec) => spec.type in registry
