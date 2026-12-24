import { defineConfig } from 'vite'

// The second built file: what custom figures draw with. The server puts it in their frame.
export default defineConfig({
  define: { 'process.env.NODE_ENV': '"production"' },
  build: {
    target: 'es2022',
    outDir: '../tools',
    emptyOutDir: false,
    lib: { entry: 'src/frame/runtime.tsx', formats: ['iife'], name: 'PrimerRuntime', fileName: () => 'figure_runtime.js' },
  },
})
