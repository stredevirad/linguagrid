import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { VitePWA } from 'vite-plugin-pwa'
import { defineConfig } from 'vite'

// LinguaGrid web UI. Everything (JS, CSS, Noto fonts) is bundled into web/dist, which FastAPI serves:
// no CDN, nothing fetched from the internet at runtime.
export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    VitePWA({
      // Service worker precaches the app shell + fonts so the phone page (/m) keeps working offline (P6).
      registerType: 'autoUpdate',
      manifest: {
        name: 'LinguaGrid',
        short_name: 'LinguaGrid',
        description: 'Offline translation & localization for solar operations',
        theme_color: '#f59e0b',
        background_color: '#ffffff',
        display: 'standalone',
        start_url: '/m',
        icons: [{ src: '/favicon.svg', sizes: 'any', type: 'image/svg+xml' }],
      },
      workbox: {
        globPatterns: ['**/*.{js,css,html,svg,png,ico,woff,woff2}'],
        navigateFallbackDenylist: [/^\/api/, /^\/docs/, /^\/openapi\.json/],
      },
    }),
  ],
  server: {
    // During `npm run dev`, forward API calls to the FastAPI server.
    proxy: { '/api': 'http://localhost:8000' },
  },
})
