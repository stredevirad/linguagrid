// Phone view at /m: the field-app mock in any of the six languages (Arabic right-to-left) and the three report /
// quote / form templates, rendered for that language.
//
// How it stays useful offline:
//  1. On every load it first shows what is saved in localStorage (instant, no network).
//  2. Then it asks the laptop for every saved app bundle (GET /api/bundles/{lang}) and every localized template,
//     rendered with the template's example values (POST /api/templates/{id}/render - no model call), and saves
//     the lot in localStorage.
//  3. If the laptop is unreachable it keeps showing the saved copy and says so.
// The service worker (lib/pwa.ts) makes the page itself reload without the laptop (USB / localhost only).
// Translation itself always runs on the laptop; the phone only carries content that was localized there.
import { useCallback, useEffect, useState } from 'react'
import { api, langAttrs, LANGS, type Lang, type RenderResult, type Template } from '../api'
import { PhoneMock } from '../components/PhoneMock'
import { DocPreview, Spinner } from '../components/ui'
import { FIELD_APP } from '../lib/samples'
import { usePwaStatus } from '../lib/pwa'

const CACHE_KEY = 'linguagrid.phone.v1'
const LANG_KEY = 'linguagrid.phone.lang'
const TIMEOUT_MS = 8000

type Json = Record<string, unknown>

interface CachedTemplate {
  id: number
  name: string
  kind: Exclude<Template['kind'], 'docx'>
  renders: Partial<Record<Lang, Pick<RenderResult, 'dir' | 'body'>>>
}

interface PhoneCache {
  savedAt: string
  bundles: Partial<Record<Lang, Json>>
  templates: CachedTemplate[]
}

function readCache(): PhoneCache | null {
  try {
    const raw = localStorage.getItem(CACHE_KEY)
    return raw ? (JSON.parse(raw) as PhoneCache) : null
  } catch {
    return null
  }
}

function writeCache(cache: PhoneCache) {
  try {
    localStorage.setItem(CACHE_KEY, JSON.stringify(cache))
  } catch {
    /* storage full or blocked: the page still works from memory until it is closed */
  }
}

/** Everything the phone needs, fetched from the laptop. Throws if the laptop cannot be reached. */
async function fetchEverything(): Promise<PhoneCache> {
  const signal = AbortSignal.timeout(TIMEOUT_MS)
  const bundles: Partial<Record<Lang, Json>> = {}
  const results = await Promise.allSettled(
    LANGS.map(async (l) => {
      bundles[l.code] = await api.phone.getBundle(l.code, signal)
    }),
  )
  // A language with no saved bundle is a 404 (fine); status 0 means the laptop is not reachable at all.
  const unreachable = results.find((r) => r.status === 'rejected' && (r.reason as { status?: number }).status === 0)
  if (unreachable) throw (unreachable as PromiseRejectedResult).reason

  const list = await api.phone.listTemplates(signal)
  const templates: CachedTemplate[] = []
  // Word templates are files to download, not something to read on a phone screen: left out here.
  for (const t of list.filter((t) => t.kind !== 'docx')) {
    const langs = [...new Set([t.src, ...t.localized])]
    const renders: CachedTemplate['renders'] = {}
    await Promise.allSettled(
      langs.map(async (lang) => {
        const r = await api.phone.renderExample(t.id, lang, signal)
        renders[lang] = { dir: r.dir, body: r.body }
      }),
    )
    templates.push({ id: t.id, name: t.name, kind: t.kind as CachedTemplate['kind'], renders })
  }
  return { savedAt: new Date().toISOString(), bundles, templates }
}

const timeOf = (iso: string) => new Date(iso).toLocaleString([], { dateStyle: 'short', timeStyle: 'short' })

export default function PhoneApp() {
  const [cache, setCache] = useState<PhoneCache | null>(readCache)
  const [lang, setLang] = useState<Lang>(() => (localStorage.getItem(LANG_KEY) as Lang) || 'ml')
  const [link, setLink] = useState<'checking' | 'live' | 'unreachable'>('checking')
  const [templateId, setTemplateId] = useState<number | null>(null)
  const pwa = usePwaStatus()

  const refresh = useCallback(async () => {
    setLink('checking')
    try {
      const fresh = await fetchEverything()
      writeCache(fresh)
      setCache(fresh)
      setLink('live')
    } catch {
      setLink('unreachable')
    }
  }, [])

  useEffect(() => {
    // The first refresh runs once the page is up; it only updates state when the laptop answers (or not).
    const t = setTimeout(refresh, 0)
    return () => clearTimeout(t)
  }, [refresh])

  const chooseLang = (code: Lang) => {
    setLang(code)
    localStorage.setItem(LANG_KEY, code)
  }

  const bundle = cache?.bundles[lang] ?? (lang === 'en' ? FIELD_APP : undefined)
  const templates = cache?.templates ?? []
  const template = templates.find((t) => t.id === templateId) ?? templates[0]
  const rendered = template?.renders[lang]

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      <header className="sticky top-0 z-10 border-b border-slate-200 bg-white px-3 py-2 shadow-sm">
        <div className="flex items-center gap-2">
          <h1 className="text-xl font-bold tracking-tight">
            Lingua<span className="text-amber-600">Grid</span>
          </h1>
          <span className="rounded-full bg-green-600 px-2.5 py-0.5 text-xs font-bold tracking-wide text-white">● OFFLINE</span>
          <a href="/" className="ms-auto text-sm text-slate-500 underline">
            Desktop
          </a>
        </div>
        <div className="mt-1 flex flex-wrap gap-x-3 gap-y-1 text-xs" role="status">
          {link === 'checking' && <Spinner label="Checking the laptop…" />}
          {link === 'live' && cache && (
            <span className="font-semibold text-green-700">Live from laptop · saved {timeOf(cache.savedAt)}</span>
          )}
          {link === 'unreachable' &&
            (cache ? (
              <span className="font-semibold text-amber-700">Laptop not reachable · saved copy from {timeOf(cache.savedAt)}</span>
            ) : (
              <span className="font-semibold text-red-700">Laptop not reachable and nothing saved yet</span>
            ))}
          {pwa === 'ready' && <span className="font-semibold text-green-700">✓ Ready offline (reload works)</span>}
          {pwa === 'installing' && <span className="text-slate-500">Saving the app for offline use…</span>}
          {pwa === 'unsupported' && <span className="text-slate-500">Saved copy kept · reload needs the laptop</span>}
        </div>
      </header>

      <main className="mx-auto flex max-w-xl flex-col gap-4 p-3">
        <nav aria-label="Language" className="grid grid-cols-3 gap-2">
          {LANGS.map((l) => (
            <button
              key={l.code}
              type="button"
              onClick={() => chooseLang(l.code)}
              aria-pressed={lang === l.code}
              className={`min-h-12 rounded-xl border-2 px-2 text-base font-semibold ${
                lang === l.code ? 'border-amber-500 bg-amber-50 text-slate-950' : 'border-slate-200 bg-white text-slate-700'
              }`}
            >
              <span {...langAttrs(l.code)}>{l.native}</span>
            </button>
          ))}
        </nav>

        <section aria-label="Field app">
          <h2 className="mb-2 text-sm font-bold uppercase tracking-wide text-slate-500">Field app</h2>
          <PhoneMock
            bundle={bundle}
            lang={lang}
            emptyText={
              cache
                ? 'This language has no saved app strings yet: translate them in the App UI strings tab on the laptop.'
                : 'Nothing saved yet: open this page once while the laptop is reachable.'
            }
          />
        </section>

        <section aria-label="Reports and forms" className="rounded-xl bg-white p-3 shadow-sm">
          <h2 className="mb-2 text-sm font-bold uppercase tracking-wide text-slate-500">Reports &amp; forms</h2>
          {templates.length === 0 ? (
            <p className="text-sm text-slate-500">
              {link === 'checking' ? 'Loading…' : 'No templates saved yet: open this page once while the laptop is reachable.'}
            </p>
          ) : (
            <>
              <div className="mb-3 flex flex-wrap gap-2">
                {templates.map((t) => (
                  <button
                    key={t.id}
                    type="button"
                    onClick={() => setTemplateId(t.id)}
                    aria-pressed={t.id === template?.id}
                    className={`min-h-10 rounded-lg border px-3 text-sm font-semibold ${
                      t.id === template?.id ? 'border-amber-500 bg-amber-50' : 'border-slate-300 bg-white text-slate-700'
                    }`}
                  >
                    {t.name}
                  </button>
                ))}
              </div>
              {rendered ? (
                <div dir={rendered.dir} className="phone-doc">
                  <DocPreview kind={template.kind} body={rendered.body} lang={lang} />
                </div>
              ) : (
                <p className="text-sm text-slate-500">
                  Not localized into this language yet: press “Localize” in the Templates tab on the laptop.
                </p>
              )}
            </>
          )}
        </section>

        <button
          type="button"
          onClick={refresh}
          disabled={link === 'checking'}
          className="min-h-12 rounded-xl bg-slate-800 px-4 text-base font-semibold text-white disabled:opacity-50"
        >
          Refresh from laptop
        </button>
      </main>

      <footer className="mx-auto max-w-xl px-3 pb-6 text-xs text-slate-500">
        Translation runs on the laptop (NLLB-200, no internet). This phone keeps the localized content, so it works
        with the cable unplugged. <span className="whitespace-nowrap">Build {__BUILD_ID__}</span>
      </footer>
    </div>
  )
}
