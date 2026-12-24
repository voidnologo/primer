import { createContext, use } from 'react'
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
export function Article({ text }: { text: string }) {
  return (
    <Markdown remarkPlugins={[gfm]} components={safe} skipHtml>
      {text}
    </Markdown>
  )
}
