import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig(({ mode }) => ({
  plugins: [react()],
  // `pnpm perf` builds in "perf" mode, with React's profiling build: a production bundle in which
  // <Profiler> still reports how long each render took
  resolve: mode === 'perf' ? { alias: { 'react-dom/client': 'react-dom/profiling' } } : {},
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    coverage: {
      provider: 'v8',
      include: ['src/**/*.{ts,tsx}'],
      // main.tsx only mounts App into index.html; tests render App directly
      exclude: ['src/main.tsx', 'src/test/**', 'src/**/*.test.{ts,tsx}'],
      thresholds: { lines: 100, functions: 100, branches: 100, statements: 100 },
    },
  },
}))
