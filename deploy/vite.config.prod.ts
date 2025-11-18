/**
 * Production Vite config for deployment at dulzoltan.hu/ortholog-tool/
 *
 * Usage:
 *   cp deploy/vite.config.prod.ts frontend/vite.config.ts
 *   cd frontend && npm run build
 *   # Upload dist/ to server
 *
 * Or: VITE_BASE=/ortholog-tool/ npm run build
 */
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'

export default defineConfig({
  plugins: [react()],
  base: '/ortholog-tool/',
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/ortholog-tool/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/ortholog-tool/, ''),
      },
    },
  },
})
