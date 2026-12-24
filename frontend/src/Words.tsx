import { createContext, use, useEffect, useId, useRef } from 'react'
import { Drawing } from './figures'
import type { Figure } from './link'
import Markdown, { type Components } from 'react-markdown'
import gfm from 'remark-gfm'

/** Brings an earlier figure back to the panel. */
export const Recall = createContext<(id: string) => void>(() => {})

/** Words the learner asked about, with what they mean. Each can be opened wherever it comes up again. */
export const Terms = createContext<Map<string, string>>(new Map())

const plain = (word: string) => word.toLowerCase()
type Node = { type: string; tagName?: string; value?: string; properties?: object; children?: Node[] }

/** Marks the first use of each explained word in a passage, leaving code, links and headings alone. */
function markTerms(terms: Map<string, string>) {
  const words = [...terms.keys()].sort((a, b) => b.length - a.length).map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))
  const find = new RegExp(`(?<![\\p{L}\\p{N}])(${words.join('|')})(?:es|s)?(?![\\p{L}\\p{N}])`, 'giu')
  return () => (tree: Node) => {
    const seen = new Set<string>()
    const walk = (node: Node) => {
      node.children = node.children?.flatMap((child) => {
        if (child.type !== 'text') {
          if (!/^(a|code|pre|h\d)$/.test(child.tagName ?? '')) walk(child)
          return [child]
        }
        const text = child.value ?? ''
        const out: Node[] = []
        let from = 0
        for (const m of text.matchAll(find)) {
          const term = plain(m[1]!)
          if (seen.has(term)) continue
          seen.add(term)
          out.push({ type: 'text', value: text.slice(from, m.index) })
          out.push({ type: 'element', tagName: 'dfn', properties: { title: term }, children: [{ type: 'text', value: m[0] }] })
          from = m.index + m[0].length
        }
        return from ? [...out, { type: 'text', value: text.slice(from) }] : [child]
      })
    }
    walk(tree)
  }
}

function Term({ term, children }: { term: string; children?: React.ReactNode }) {
  const meaning = use(Terms).get(term)
  const id = useId()
  const word = useRef<HTMLButtonElement>(null)
  const note = useRef<HTMLSpanElement>(null)
  useEffect(() => {
    const shut = () => note.current?.matches(':popover-open') && note.current.hidePopover()
    addEventListener('scroll', shut, true)
    return () => removeEventListener('scroll', shut, true)
  }, [])
  const place = () => {
    const [at, box] = [word.current!.getBoundingClientRect(), note.current!]
    box.style.left = `${Math.max(12, Math.min(at.left, innerWidth - box.offsetWidth - 12))}px`
    box.style.top = `${at.bottom + 8 + box.offsetHeight > innerHeight ? at.top - box.offsetHeight - 8 : at.bottom + 8}px`
  }
  return (
    <>
      <button ref={word} type="button" className="known" popoverTarget={id}>
        {children}
      </button>
      <span ref={note} id={id} popover="auto" className="meaning" onBeforeToggle={place} onToggle={(e) => e.newState === 'open' && place()}>
        <Terms value={new Map()}>
          <Words line>{meaning ?? ''}</Words>
        </Terms>
      </span>
    </>
  )
}

function Link({ href = '', children }: { href?: string; children?: React.ReactNode }) {
  const recall = use(Recall)
  if (href.startsWith('#'))
    return (
      <button type="button" className="see" onClick={() => recall(href.slice(1))}>
        {children}
      </button>
    )
  return (
    <a href={href} target="_blank" rel="noreferrer">
      {children}
    </a>
  )
}

const safe: Components = {
  dfn: ({ title, children }) => <Term term={title ?? ''}>{children}</Term>,
  a: ({ href, children }) => <Link href={href}>{children}</Link>,
  img: ({ alt }) => <em>[Picture: {alt || 'no description'}]</em>,
}
const inline: Components = { ...safe, p: ({ children }) => <>{children}</> }

/** Claude's words. They arrive as Markdown; raw HTML in them is shown as text, never run. */
export function Words({ children, line = false }: { children: string; line?: boolean }) {
  const terms = use(Terms)
  return (
    <Markdown remarkPlugins={[gfm]} rehypePlugins={terms.size ? [markTerms(terms)] : []} components={line ? inline : safe}>
      {children}
    </Markdown>
  )
}

/** A saved article: hidden comments in it are notes to primer, not to the reader. */
export function Article({ text, figures }: { text: string; figures: Record<string, Figure> }) {
  const parts: Components = {
    ...safe,
    // A picture of one of this lesson's figures is shown as the figure itself, still working.
    img: ({ src, alt }) => {
      const fig = figures[String(src).match(/^figures\/([\w-]+)\.svg$/)?.[1] ?? '']
      if (!fig) return <em>[Picture: {alt || 'no description'}]</em>
      return (
        <figure aria-label={alt}>
          <figcaption>
            <b>{fig.title}</b>
            {fig.caption && <Words>{fig.caption}</Words>}
          </figcaption>
          <Drawing fig={fig} open />
        </figure>
      )
    },
    p: ({ node, children }) => {
      const only = node?.children.length === 1 ? node.children[0] : undefined
      return only?.type === 'element' && only.tagName === 'img' ? <>{children}</> : <p>{children}</p>
    },
  }
  return (
    <Markdown remarkPlugins={[gfm]} components={parts} skipHtml>
      {text}
    </Markdown>
  )
}
