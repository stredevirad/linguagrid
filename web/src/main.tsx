import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

// Noto fonts for all six languages, bundled by Vite from @fontsource (no Google Fonts CDN, works offline).
import '@fontsource/noto-sans/400.css'
import '@fontsource/noto-sans/700.css'
import '@fontsource/noto-sans-devanagari/400.css'
import '@fontsource/noto-sans-devanagari/700.css'
import '@fontsource/noto-sans-malayalam/400.css'
import '@fontsource/noto-sans-malayalam/700.css'
import '@fontsource/noto-sans-tamil/400.css'
import '@fontsource/noto-sans-tamil/700.css'
import '@fontsource/noto-sans-arabic/400.css'
import '@fontsource/noto-sans-arabic/700.css'

import './index.css'
import App from './App.tsx'
import PhoneApp from './phone/PhoneApp.tsx'
import ErrorBoundary from './components/ErrorBoundary.tsx'
import { startPwa } from './lib/pwa'

// The service worker: offline reload + automatic switch to a new build (see lib/pwa.ts).
startPwa()

// /m is the phone view; every other path is the desktop UI (tabs live in the URL hash).
const isPhone = /^\/m\/?$/.test(window.location.pathname)

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ErrorBoundary>{isPhone ? <PhoneApp /> : <App />}</ErrorBoundary>
  </StrictMode>,
)
