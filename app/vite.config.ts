import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  base: './',
  plugins: [react()],
  server: { fs: { allow: ['..'] } },
  build: { chunkSizeWarningLimit: 1500 },
  test: { environment: 'jsdom', environmentOptions: { jsdom: { url: 'http://localhost/' } } },
})
