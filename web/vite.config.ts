import { execFileSync } from 'node:child_process'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { VitePWA } from 'vite-plugin-pwa'
import { defineConfig } from 'vite'

/** "2026-12-05 15:42 · d2b9eb9": shown in the footer of / and /m, so you can see which build a phone is showing.
 * The time is what identifies a build (the commit hash is the last commit, which is older than uncommitted work). */
function buildId(): string {
  const d = new Date()
  const pad = (n: number) => String(n).padStart(2, '0')
  const time = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
  try {
    const hash = execFileSync('git', ['rev-parse', '--short', 'HEAD'], { stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim()
    return `${time} · ${hash}`
  } catch {
    return time
  }
}

// LinguaGrid web UI. Everything (JS, CSS, Noto fonts) is bundled into web/dist, which FastAPI serves:
// no CDN, nothing fetched from the internet at runtime.
export default defineConfig({
  define: {
    __BUILD_ID__: JSON.stringify(buildId()),
  },
  plugins: [
    react(),
    tailwindcss(),
    VitePWA({
      // autoUpdate = the new service worker skips waiting and claims open pages as soon as it is installed;
      // src/lib/pwa.ts calls registerSW({ immediate: true }), which then reloads the page once. So after
      // `npm run build` the next load shows the new build, never a stale screen.
      registerType: 'autoUpdate',
      injectRegister: false, // registered by src/lib/pwa.ts (virtual:pwa-register), not by an injected script
      includeManifestIcons: false, // the icons are already in globPatterns below (avoids listing them twice)
      manifest: {
        name: 'LinguaGrid',
        short_name: 'LinguaGrid',
        description: 'Offline translation & localization for solar operations',
        theme_color: '#f59e0b',
        background_color: '#ffffff',
        display: 'standalone',
        start_url: '/m',
        scope: '/',
        icons: [
          { src: '/icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: '/icon-512.png', sizes: '512x512', type: 'image/png' },
          { src: '/icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
          { src: '/favicon.svg', sizes: 'any', type: 'image/svg+xml' },
        ],
      },
      workbox: {
        // App shell: index.html (served for /m too), JS, CSS, icons and the @fontsource Noto fonts. .woff2 is listed
        // explicitly: it is the font format every current browser uses, so without it the Malayalam, Tamil,
        // Devanagari and Arabic text would fall back to system fonts after the cable is unplugged.
        globPatterns: ['**/*.{js,css,html,svg,png,ico,webmanifest}', '**/*.woff2'],
        navigateFallback: '/index.html',
        // Server routes that are not the React app: never answer them with index.html from the cache.
        navigateFallbackDenylist: [/^\/api/, /^\/docs/, /^\/openapi\.json/, /^\/static\//],
        cleanupOutdatedCaches: true, // drop the previous build's precache once the new one is active
        // Set explicitly: with vite-plugin-pwa 2.0.0 + injectRegister false, the generated sw.js only listened for a
        // SKIP_WAITING message, so a new build stayed "waiting" (stale screen) until every tab was closed -
        // measured on the S24. With these two the new service worker activates and takes over open pages at once.
        skipWaiting: true,
        clientsClaim: true,
      },
    }),
  ],
  server: {
    // During `npm run dev`, forward API calls to the FastAPI server.
    proxy: { '/api': 'http://localhost:8000' },
  },
})
