import react from '@vitejs/plugin-react'
import { rename } from 'node:fs/promises'
import { defineConfig, type Plugin } from 'vite'
import { viteSingleFile } from 'vite-plugin-singlefile'

// Two pages from one source. `live` talks to the local bridge. `review` is the saved lesson:
// the connection code is compiled out, and its policy forbids any network request at all.
const REVIEW_POLICY =
  "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; font-src data:; base-uri 'none'; form-action 'none'"

export default defineConfig(({ mode }) => ({
  define: { __LIVE__: JSON.stringify(mode === 'live') },
  build: { emptyOutDir: false, modulePreload: { polyfill: false }, target: 'es2022' },
  plugins: [
    react(),
    viteSingleFile(),
    {
      name: 'primer-page',
      transformIndexHtml: (html) =>
        html.replace(
          '%POLICY%',
          mode === 'review' ? `<meta http-equiv="Content-Security-Policy" content="${REVIEW_POLICY}" />` : '',
        ),
      closeBundle: () => rename('dist/index.html', `dist/${mode}.html`),
    } satisfies Plugin,
  ],
}))
