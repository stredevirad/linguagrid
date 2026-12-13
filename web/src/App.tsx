// LinguaGrid web UI: header (OFFLINE badge, engine name) and the three Challenge 1 tabs: Proposals (Phase 1),
// Playground (Phase 2) and Packs. The overnight build's tabs are kept behind the "Legacy" switch (not in scope).
// The selected tab is kept in the URL hash (#proposals, #playground, ...) so a reload stays on the same tab.
import { useEffect, useState } from 'react'
import { api, type Health } from './api'
import TranslateTab from './tabs/TranslateTab'
import AppStringsTab from './tabs/AppStringsTab'
import ChatTab from './tabs/ChatTab'
import DocumentsTab from './tabs/DocumentsTab'
import TemplatesTab from './tabs/TemplatesTab'
import GlossaryTab from './tabs/GlossaryTab'
import PlaygroundTab from './tabs/PlaygroundTab'
import PacksTab from './tabs/PacksTab'
import ProposalsTab from './tabs/ProposalsTab'

const MAIN = ['proposals', 'playground', 'packs']
const TABS = [
  { id: 'proposals', label: 'Proposals', Component: ProposalsTab },
  { id: 'playground', label: 'Playground', Component: PlaygroundTab },
  { id: 'packs', label: 'Packs', Component: PacksTab },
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
  return (TABS.find((t) => t.id === id)?.id ?? 'proposals') as TabId
}

export default function App() {
  const [tab, setTab] = useState<TabId>(tabFromHash)
  const [health, setHealth] = useState<Health | null>(null)
  const [serverDown, setServerDown] = useState(false)
  const [legacy, setLegacy] = useState(() => !MAIN.includes(tabFromHash()))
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
          <span className="text-sm text-slate-600">{health?.engine ?? 'IndicTrans2 distilled 200M · int8 · CTranslate2 (CPU)'}</span>
          <span className="ml-auto text-xs text-slate-500">
            {serverDown ? (
              <span className="font-semibold text-red-700">Server not reachable</span>
            ) : health ? (
              <>
                {health.model_loaded ? 'model installed' : <span className="text-red-700">model not installed</span>} · model
                calls {health.model_calls ?? '–'}
              </>
            ) : (
              'connecting…'
            )}
          </span>
        </div>
        <nav className="mx-auto max-w-6xl overflow-x-auto px-2" aria-label="Tabs">
          <ul className="flex min-w-max gap-1">
            {TABS.filter((t) => legacy || MAIN.includes(t.id)).map((t) => (
              <li key={t.id}>
                <a
                  href={`#${t.id}`}
                  aria-current={tab === t.id ? 'page' : undefined}
                  className={`block whitespace-nowrap border-b-4 px-3 py-2 text-base font-semibold ${
                    tab === t.id ? 'border-amber-500 text-slate-900' : 'border-transparent text-slate-500 hover:text-slate-800'
                  }`}
                >
                  {MAIN.includes(t.id) ? t.label : <span className="text-slate-400">{t.label}</span>}
                </a>
              </li>
            ))}
            <li className="ml-auto self-center">
              <label className="flex items-center gap-1 px-2 text-xs text-slate-400" title="Overnight-build tabs, not part of Challenge 1">
                <input type="checkbox" checked={legacy} onChange={(e) => setLegacy(e.target.checked)} /> Legacy
              </label>
            </li>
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
        Runs entirely on this laptop · no paid APIs · no network calls · build {__BUILD_ID__}
      </footer>
    </div>
  )
}
