// LinguaGrid web UI: header (OFFLINE badge, engine name) and the six tabs of CLAUDE.md "Web UI".
// The selected tab is kept in the URL hash (#translate, #app-strings, ...) so a reload stays on the same tab.
import { useEffect, useState } from 'react'
import { api, type Health } from './api'
import TranslateTab from './tabs/TranslateTab'
import AppStringsTab from './tabs/AppStringsTab'
import ChatTab from './tabs/ChatTab'
import DocumentsTab from './tabs/DocumentsTab'
import TemplatesTab from './tabs/TemplatesTab'
import GlossaryTab from './tabs/GlossaryTab'

const TABS = [
  { id: 'translate', label: 'Translate', Component: TranslateTab },
  { id: 'app-strings', label: 'App UI strings', Component: AppStringsTab },
  { id: 'chat', label: 'Chat', Component: ChatTab },
  { id: 'documents', label: 'Documents', Component: DocumentsTab },
  { id: 'templates', label: 'Templates', Component: TemplatesTab },
  { id: 'glossary', label: 'Glossary & Memory', Component: GlossaryTab },
] as const

type TabId = (typeof TABS)[number]['id']
const tabFromHash = (): TabId => {
  const id = window.location.hash.slice(1)
  return (TABS.find((t) => t.id === id)?.id ?? 'translate') as TabId
}

export default function App() {
  const [tab, setTab] = useState<TabId>(tabFromHash)
  const [health, setHealth] = useState<Health | null>(null)
  const [serverDown, setServerDown] = useState(false)
  // Tabs stay mounted once opened, so switching away and back keeps their results.
  const [opened, setOpened] = useState<Set<TabId>>(() => new Set([tabFromHash()]))

  useEffect(() => {
    const onHash = () => setTab(tabFromHash())
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  useEffect(() => {
    setOpened((s) => (s.has(tab) ? s : new Set([...s, tab])))
  }, [tab])

  // Health every 5 s: model status and how many model calls the server has made (0 after serving saved content).
  useEffect(() => {
    let alive = true
    const load = () =>
      api
        .health()
        .then((h) => alive && (setHealth(h), setServerDown(false)))
        .catch(() => alive && setServerDown(true))
    load()
    const t = setInterval(load, 5000)
    return () => {
      alive = false
      clearInterval(t)
    }
  }, [])

  return (
    <div className="min-h-screen bg-white text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-3 gap-y-1 px-4 py-3">
          <h1 className="text-2xl font-bold tracking-tight">
            Lingua<span className="text-amber-600">Grid</span>
          </h1>
          <span
            className="rounded-full bg-green-600 px-3 py-1 text-xs font-bold tracking-wide text-white"
            title="No internet needed: the model, fonts and app all run on this laptop"
          >
            ● OFFLINE
          </span>
          <span className="text-sm text-slate-600">{health?.engine ?? 'NLLB-200 distilled 600M · int8 · CTranslate2 (CPU)'}</span>
          <span className="ml-auto text-xs text-slate-500">
            {serverDown ? (
              <span className="font-semibold text-red-700">Server not reachable</span>
            ) : health ? (
              <>
                {health.model_loaded ? 'model ready' : <span className="text-red-700">model not loaded</span>} · glossary{' '}
                {health.glossary_version} · model calls {health.model_calls ?? '–'}
              </>
            ) : (
              'connecting…'
            )}
          </span>
        </div>
        <nav className="mx-auto max-w-6xl overflow-x-auto px-2" aria-label="Tabs">
          <ul className="flex min-w-max gap-1">
            {TABS.map((t) => (
              <li key={t.id}>
                <a
                  href={`#${t.id}`}
                  aria-current={tab === t.id ? 'page' : undefined}
                  className={`block whitespace-nowrap border-b-4 px-3 py-2 text-base font-semibold ${
                    tab === t.id ? 'border-amber-500 text-slate-900' : 'border-transparent text-slate-500 hover:text-slate-800'
                  }`}
                >
                  {t.label}
                </a>
              </li>
            ))}
          </ul>
        </nav>
      </header>
      <main className="mx-auto max-w-6xl px-3 py-4 sm:px-4">
        {TABS.map(({ id, Component }) =>
          opened.has(id) ? (
            <div key={id} hidden={tab !== id}>
              <Component />
            </div>
          ) : null,
        )}
      </main>
      <footer className="mx-auto max-w-6xl px-4 pb-6 text-xs text-slate-400">
        Runs entirely on this laptop · no paid APIs · API docs at <a className="underline" href="/docs">/docs</a> ·
        phone view at <a className="underline" href="/m">/m</a> · build {__BUILD_ID__}
      </footer>
    </div>
  )
}
