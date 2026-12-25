import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

/**
 * The desktop page is opened straight from disk, where browsers refuse module scripts.
 * So this makes one plain script with tiles and books inside. Pages and covers stay where they are in the repository.
 * File names are fixed, so git only has to send what changed.
 */
export default defineConfig({
  base: './',
  publicDir: false,
  plugins: [react()],
  define: { 'import.meta.env.VITE_READER': '"app/public/reader"', 'import.meta.env.VITE_COVERS': '"docs/covers"' },
  build: {
    outDir: '../desktop', emptyOutDir: true, assetsInlineLimit: 1e6, modulePreload: false, chunkSizeWarningLimit: 1e5,
    rolldownOptions: {
      input: 'src/desktop/main.tsx',
      output: { format: 'iife', codeSplitting: false, entryFileNames: 'app.js', assetFileNames: 'app[extname]' },
      // Two phone-only plugins mention import.meta in code that never runs here.
      onLog: (level, log, handle) => { if (log.code !== 'EMPTY_IMPORT_META') handle(level, log) },
    },
  },
})
