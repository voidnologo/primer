import { createContext, use } from 'react'
import { Drawing } from './figures'
import type { Figure } from './link'
import Markdown, { type Components } from 'react-markdown'
import gfm from 'remark-gfm'

/** Brings an earlier figure back to the panel. */
export const Recall = createContext<(id: string) => void>(() => {})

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
  a: ({ href, children }) => <Link href={href}>{children}</Link>,
  img: ({ alt }) => <em>[Picture: {alt || 'no description'}]</em>,
}
const inline: Components = { ...safe, p: ({ children }) => <>{children}</> }

/** Claude's words. They arrive as Markdown; raw HTML in them is shown as text, never run. */
export function Words({ children, line = false }: { children: string; line?: boolean }) {
  return (
    <Markdown remarkPlugins={[gfm]} components={line ? inline : safe}>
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
