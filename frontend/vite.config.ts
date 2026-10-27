import { fileURLToPath, URL } from 'node:url'

import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

// The dev server proxies /api to the FastAPI backend so the browser sees a
// single origin. This removes CORS from the development path entirely and
// keeps VITE_API_BASE_URL empty by default.
const BACKEND_ORIGIN = process.env.VITE_BACKEND_ORIGIN ?? 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    // Bind IPv4 explicitly. Vite otherwise binds ::1 only on Windows, while
    // macOS resolves localhost to 127.0.0.1 first - the two machines would
    // then disagree about whether the dev server is reachable.
    host: '127.0.0.1',
    port: 5173,
    proxy: {
      '/api': {
        target: BACKEND_ORIGIN,
        changeOrigin: true,
      },
    },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test/setup.ts'],
    include: ['src/**/*.{test,spec}.{ts,tsx}'],
    coverage: {
      provider: 'v8',
      include: ['src/**/*.{ts,tsx}'],
      exclude: ['src/**/*.{test,spec}.{ts,tsx}', 'src/test/**'],
      // A floor, not a target. Set just under where the suite actually sits
      // so an honest refactor does not trip it, but deleting tests does.
      //
      // The uncovered half is mostly code that needs a real browser to mean
      // anything - the WebGL view, the MediaPipe wrapper, the camera panels.
      // Those are exercised by the Playwright suite instead, which is why
      // this number is a floor on unit coverage rather than a claim about
      // how much of the app is tested.
      thresholds: {
        statements: 50,
        lines: 50,
        functions: 50,
        branches: 44,
      },
    },
  },
})
