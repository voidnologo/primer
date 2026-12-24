import Markdown, { type Components } from 'react-markdown'
import gfm from 'remark-gfm'

const safe: Components = {
  a: ({ href, children }) => (
    <a href={href} target="_blank" rel="noreferrer">
      {children}
    </a>
  ),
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
