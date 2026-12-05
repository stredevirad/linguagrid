// Service worker (PWA) registration and a tiny status store the pages can show.
//
// The service worker precaches the app shell (index.html, JS, CSS, every .woff2 Noto font), so after one visit the
// page reloads with no server at all. registerType 'autoUpdate' (vite.config.ts) makes a NEW build's service worker
// take over as soon as it is installed, and registerSW({ immediate: true }) then reloads the page once, so a rebuild
// never leaves a stale screen: the next load shows the new build (check the build stamp in the footer).
//
// Chrome only runs service workers on a "secure context": https, or http://localhost (the USB `adb reverse` demo).
// Over the hotspot (http://192.168.x.x:8000) there is no service worker; the phone page still keeps its data in
// localStorage, but a reload needs the laptop.
import { useSyncExternalStore } from 'react'
import { registerSW } from 'virtual:pwa-register'

/** unsupported = no service worker here (not a secure context) · installing = first download · ready = works offline */
export type PwaStatus = 'unsupported' | 'installing' | 'ready'

let status: PwaStatus = 'serviceWorker' in navigator ? 'installing' : 'unsupported'
const listeners = new Set<() => void>()
const setStatus = (s: PwaStatus) => {
  status = s
  listeners.forEach((l) => l())
}

/** Register the service worker once, at startup (main.tsx). */
export function startPwa() {
  if (status === 'unsupported') return
  // Every open tab reloads when a NEW build's service worker takes over (registerSW alone only reloads the tab
  // that found the update; a second tab kept the old build - measured on the S24). Not on the very first install:
  // then there was no previous controller and the page is already the current build.
  const hadController = Boolean(navigator.serviceWorker.controller)
  let reloading = false
  navigator.serviceWorker.addEventListener('controllerchange', () => {
    if (!hadController || reloading) return
    reloading = true
    window.location.reload()
  })
  registerSW({
    immediate: true,
    onOfflineReady: () => setStatus('ready'),
    onRegisterError: () => setStatus('unsupported'),
  })
  // An active service worker has finished precaching the whole app shell (install waits for the precache).
  navigator.serviceWorker.ready.then(() => setStatus('ready'))
}

export function usePwaStatus(): PwaStatus {
  return useSyncExternalStore(
    (cb) => {
      listeners.add(cb)
      return () => listeners.delete(cb)
    },
    () => status,
  )
}
