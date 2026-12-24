import react from '@vitejs/plugin-react'
import { rename, rm } from 'node:fs/promises'
import { defineConfig } from 'vite'
import { viteSingleFile } from 'vite-plugin-singlefile'

// One file with everything in it, committed as tools/lesson_page.html, so learners never need Node.
export default defineConfig({
  build: { target: 'es2022', modulePreload: { polyfill: false } },
  plugins: [
    react(),
    viteSingleFile(),
    {
      name: 'put-it-where-the-server-looks',
      async closeBundle() {
        await rename('dist/index.html', '../tools/lesson_page.html')
        await rm('dist', { recursive: true })
      },
    },
  ],
})
