// App UI strings tab: an i18next / React Native bundle (sample_content/field_app.en.json) as a grid of
// keys x languages. "Translate / sync" sends the English bundle to POST /api/localize/json: only new or changed
// keys go to the model (incremental sync), the rest are reused from the saved bundle. Clicking a cell edits it:
// PUT /api/bundles/{lang} updates the stored bundle AND writes a human translation-memory entry.
// The phone mock shows the app in any language (Arabic right-to-left); "Export" downloads one language's JSON.
import { useEffect, useMemo, useState } from 'react'
import { api, errorText, langAttrs, LANGS, TARGETS, type Lang, type LocalizeJsonResult } from '../api'
import { escapeHtml } from '../lib/markdown'
import { FIELD_APP } from '../lib/samples'
import { Button, Card, downloadBlob, ErrorBox, LangName, LangSelect, Spinner, Working } from '../components/ui'

type Json = Record<string, unknown>
const BUNDLE = 'field_app'

/** Every string in a nested bundle as [dotted.key, text], in file order. */
function flatten(data: unknown, prefix = ''): [string, string][] {
  if (typeof data === 'string') return [[prefix, data]]
  if (data && typeof data === 'object') {
    return Object.entries(data as Json).flatMap(([k, v]) => flatten(v, prefix ? `${prefix}.${k}` : k))
  }
  return []
}

const getPath = (data: unknown, key: string): string | undefined => {
  let node = data
  for (const part of key.split('.')) {
    if (!node || typeof node !== 'object') return undefined
    node = (node as Json)[part]
  }
  return typeof node === 'string' ? node : undefined
}

/** A copy of `data` with `key` set to `value` (creates missing sections). */
function setPath(data: Json, key: string, value: string): Json {
  const copy: Json = structuredClone(data)
  const parts = key.split('.')
  let node = copy
  for (const part of parts.slice(0, -1)) {
    if (!node[part] || typeof node[part] !== 'object') node[part] = {}
    node = node[part] as Json
  }
  node[parts[parts.length - 1]] = value
  return copy
}

// Example values for the phone mock (a Kochi rooftop site).
const MOCK_VALUES: Record<string, string> = {
  name: 'Meera',
  kwh: '412.5',
  percent: '8',
  count: '3',
  time: '10:40',
  inverter_id: 'INV-02',
  site_name: 'Kakkanad Rooftop',
  amount: '1,250',
  tonnes: '5.1',
  size: '48',
}

/** A string ready for the phone mock: escaped, {{values}} filled, only <b>/<i> kept as formatting. */
function mockHtml(text: string | undefined): string {
  if (!text) return ''
  return escapeHtml(text)
    .replace(/&lt;(\/?)(b|i)&gt;/g, '<$1$2>')
    .replace(/\{\{\s*(\w+)\s*\}\}/g, (m, name: string) => (name in MOCK_VALUES ? escapeHtml(MOCK_VALUES[name]) : m))
}

/** One line of the phone mock (nothing when the bundle has no such key). */
function MockLine({ text, className = '' }: { text: string | undefined; className?: string }) {
  return text ? <p className={className} dangerouslySetInnerHTML={{ __html: mockHtml(text) }} /> : null
}

function PhoneMock({ bundle, lang }: { bundle: Json | undefined; lang: Lang }) {
  const t = (key: string) => getPath(bundle, key)
  const count = Number(MOCK_VALUES.count)
  // Plural: our sample has _one / _other only. Picked here rather than by i18next, which would look for Arabic
  // _few / _many forms the bundle does not have.
  const openIssues = t(count === 1 ? 'dashboard.open_issues_one' : 'dashboard.open_issues_other')
  if (!bundle) return <p className="text-sm text-slate-500">No saved bundle for this language yet: run “Translate / sync”.</p>
  return (
    <div className="mx-auto w-full max-w-[22rem] rounded-[2rem] border-8 border-slate-800 bg-slate-800 shadow-lg">
      <div className="overflow-hidden rounded-[1.4rem] bg-slate-50" {...langAttrs(lang)}>
        <div className="bg-amber-500 px-4 py-3 text-slate-950">
          <MockLine text={t('app.title')} className="text-lg font-bold" />
        </div>
        <MockLine text={t('app.offline_banner')} className="bg-slate-700 px-4 py-2 text-xs text-white" />
        <div className="flex flex-col gap-3 p-4 text-sm">
          <MockLine text={t('dashboard.greeting')} className="text-xl font-bold" />
          <div className="rounded-xl bg-white p-3 shadow-sm">
            <MockLine text={t('dashboard.today_generation')} className="font-semibold" />
            <MockLine text={t('dashboard.expected_vs_actual')} className="text-amber-700" />
            <MockLine text={t('dashboard.last_sync')} className="text-xs text-slate-500" />
          </div>
          {openIssues && <p className="font-semibold" dangerouslySetInnerHTML={{ __html: mockHtml(openIssues) }} />}
          <div className="rounded-xl border-s-4 border-red-500 bg-white p-3 shadow-sm">
            <MockLine text={t('issues.inverter_offline')} />
            <MockLine text={t('issues.insulation_fault')} className="mt-2 text-red-800" />
            <div className="mt-3 flex flex-wrap gap-2">
              <span className="rounded-lg bg-amber-500 px-3 py-1.5 font-semibold">{t('issues.assign_button')}</span>
              <span className="rounded-lg border border-slate-300 px-3 py-1.5">{t('issues.close_issue')}</span>
            </div>
          </div>
          <div className="rounded-xl bg-white p-3 shadow-sm">
            <MockLine text={t('report.weekly_title')} className="font-bold" />
            <MockLine text={t('report.savings')} />
            <MockLine text={t('report.co2')} className="text-green-700" />
          </div>
          <div className="text-xs text-slate-500">
            {t('settings.language')} · {t('settings.download_language_pack') && <span dangerouslySetInnerHTML={{ __html: mockHtml(t('settings.download_language_pack')) }} />}
          </div>
        </div>
      </div>
    </div>
  )
}

export default function AppStringsTab() {
  const [source, setSource] = useState<Json | null>(null)
  const [bundles, setBundles] = useState<Partial<Record<Lang, Json>>>({})
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState<number | null>(null)
  const [error, setError] = useState('')
  const [last, setLast] = useState<LocalizeJsonResult | null>(null)
  const [editing, setEditing] = useState<{ key: string; lang: Lang; value: string } | null>(null)
  const [saving, setSaving] = useState(false)
  const [savedCell, setSavedCell] = useState('')
  const [phoneLang, setPhoneLang] = useState<Lang>('ar')
  const [newKey, setNewKey] = useState('')
  const [newText, setNewText] = useState('')

  // Saved bundles straight from SQLite: no model call.
  useEffect(() => {
    Promise.all(
      LANGS.map((l) =>
        api
          .getBundle(l.code, BUNDLE)
          .then((data) => [l.code, data] as const)
          .catch(() => [l.code, undefined] as const),
      ),
    )
      .then((pairs) => {
        const found: Partial<Record<Lang, Json>> = {}
        for (const [code, data] of pairs) if (data) found[code] = data
        setBundles(found)
        if (found.en) setSource(found.en)
      })
      .finally(() => setLoading(false))
  }, [])

  const rows = useMemo(() => (source ? flatten(source) : []), [source])
  const savedEnglish = bundles.en
  const changedKeys = new Set(rows.filter(([k, v]) => getPath(savedEnglish, k) !== v).map(([k]) => k))
  const translatedNow = (lang: string, key: string) => last?.targets[lang]?.translated_keys.includes(key)

  const sync = async () => {
    if (!source) return
    setError('')
    setBusy(Date.now())
    try {
      const r = await api.localizeJson(source, TARGETS, BUNDLE)
      setLast(r)
      setBundles((b) => {
        const next = { ...b, en: source }
        for (const [lang, res] of Object.entries(r.targets)) next[lang as Lang] = res.json
        return next
      })
    } catch (e) {
      setError(errorText(e))
    } finally {
      setBusy(null)
    }
  }

  const saveEdit = async () => {
    if (!editing) return
    setSaving(true)
    setError('')
    try {
      const r = await api.editBundle(editing.lang, editing.key, editing.value, BUNDLE)
      setBundles((b) => ({ ...b, [editing.lang]: r.json }))
      setSavedCell(`${editing.lang}:${editing.key}`)
      setEditing(null)
    } catch (e) {
      setError(errorText(e))
    } finally {
      setSaving(false)
    }
  }

  const addKey = () => {
    const key = newKey.trim()
    if (!source || !/^[\w-]+(\.[\w-]+)+$/.test(key) || !newText.trim()) return
    setSource(setPath(source, key, newText))
    setNewKey('')
    setNewText('')
  }

  const exportLang = (lang: Lang) => {
    const data = lang === 'en' ? source : bundles[lang]
    if (data) downloadBlob(JSON.stringify(data, null, 2) + '\n', `${BUNDLE}.${lang}.json`, 'application/json')
  }

  return (
    <div className="flex flex-col gap-4">
      <Card
        title="App UI strings"
        actions={
          <>
            <Button onClick={() => setSource(FIELD_APP)}>Load sample</Button>
            <Button kind="primary" onClick={sync} disabled={!source || busy !== null}>
              Translate / sync {changedKeys.size > 0 && source ? `(${changedKeys.size} new or changed)` : ''}
            </Button>
          </>
        }
      >
        <p className="text-sm text-slate-600">
          Bundle <code>{BUNDLE}</code> (i18next JSON for the field app). Keys are never translated. Click any translated cell to
          correct it: the correction is saved to the bundle and to translation memory as a human translation.
        </p>
        <div className="mt-2 flex flex-wrap items-center gap-3 text-sm">
          {loading && <Spinner label="Loading saved bundles…" />}
          {busy !== null && <Working label="Translating new and changed keys…" since={busy} />}
          {last && busy === null && (
            <span className="text-slate-700">
              Last sync:{' '}
              {Object.entries(last.targets)
                .map(([lang, r]) => `${lang} ${r.translated_keys.length} translated / ${r.reused_keys.length} reused`)
                .join(' · ')}
            </span>
          )}
          {!loading && !source && <span className="text-slate-500">No bundle yet: press “Load sample”.</span>}
        </div>
      </Card>

      <ErrorBox error={error} />

      {source && (
        <Card title="Strings">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[60rem] border-collapse text-sm">
              <thead>
                <tr className="bg-amber-50 text-left">
                  <th className="sticky left-0 z-10 w-40 bg-amber-50 p-2">Key</th>
                  {LANGS.map((l) => (
                    <th key={l.code} className="p-2">
                      <div className="flex items-center justify-between gap-2">
                        <LangName code={l.code} />
                        <button
                          type="button"
                          className="text-xs font-normal text-amber-700 underline disabled:text-slate-400"
                          disabled={l.code === 'en' ? !source : !bundles[l.code]}
                          onClick={() => exportLang(l.code)}
                        >
                          Export
                        </button>
                      </div>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map(([key, en]) => (
                  <tr key={key} className="border-t border-slate-200 align-top">
                    <td className="sticky left-0 z-10 w-40 min-w-40 bg-white p-2 font-mono text-xs break-words text-slate-600 shadow-[1px_0_0_#e2e8f0]">
                      {key}
                      {changedKeys.has(key) && <span className="ml-1 rounded bg-sky-100 px-1 font-sans text-sky-800">new/changed</span>}
                    </td>
                    <td className="p-2" lang="en">
                      <textarea
                        aria-label={`English text of ${key}`}
                        value={en}
                        rows={2}
                        onChange={(e) => setSource(setPath(source, key, e.target.value))}
                        className="w-full min-w-[10rem] resize-none rounded border border-transparent p-1 [field-sizing:content] hover:border-slate-300 focus:border-amber-500 focus:outline-none"
                      />
                    </td>
                    {TARGETS.map((lang) => {
                      const value = getPath(bundles[lang], key)
                      const isEditing = editing?.key === key && editing.lang === lang
                      const cellId = `${lang}:${key}`
                      return (
                        <td key={lang} className="min-w-[10rem] p-2" {...langAttrs(lang)}>
                          {isEditing ? (
                            <div className="flex flex-col gap-1">
                              <textarea
                                autoFocus
                                value={editing.value}
                                rows={3}
                                onChange={(e) => setEditing({ ...editing, value: e.target.value })}
                                className="w-full rounded border border-amber-500 p-1 text-base"
                                {...langAttrs(lang)}
                              />
                              <div className="flex gap-1" dir="ltr">
                                <Button kind="primary" onClick={saveEdit} disabled={saving || !editing.value.trim()}>
                                  Save
                                </Button>
                                <Button kind="ghost" onClick={() => setEditing(null)}>
                                  Cancel
                                </Button>
                              </div>
                            </div>
                          ) : value !== undefined ? (
                            <button
                              type="button"
                              title="Click to correct this translation"
                              onClick={() => setEditing({ key, lang, value })}
                              className={`w-full rounded p-1 text-start text-base hover:bg-amber-50 ${
                                savedCell === cellId ? 'bg-green-50 ring-1 ring-green-400' : translatedNow(lang, key) ? 'bg-sky-50' : ''
                              }`}
                            >
                              {value}
                              {savedCell === cellId && (
                                <span className="ms-1 rounded bg-green-100 px-1 text-xs text-green-800" dir="ltr">
                                  saved · human
                                </span>
                              )}
                            </button>
                          ) : (
                            <span className="text-slate-400">—</span>
                          )}
                        </td>
                      )
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="mt-3 flex flex-wrap items-end gap-2 border-t border-slate-200 pt-3">
            <label className="flex flex-col gap-1 text-sm font-semibold">
              New key
              <input
                value={newKey}
                onChange={(e) => setNewKey(e.target.value)}
                placeholder="issues.panel_cleaned"
                className="min-h-10 rounded-lg border border-slate-300 px-2 font-mono text-sm"
              />
            </label>
            <label className="flex min-w-[14rem] flex-1 flex-col gap-1 text-sm font-semibold">
              English text
              <input
                value={newText}
                onChange={(e) => setNewText(e.target.value)}
                placeholder="Panels cleaned at {{site_name}}."
                className="min-h-10 rounded-lg border border-slate-300 px-2 text-base font-normal"
              />
            </label>
            <Button onClick={addKey} disabled={!/^[\w-]+(\.[\w-]+)+$/.test(newKey.trim()) || !newText.trim()}>
              Add key
            </Button>
            <span className="text-xs text-slate-500">Then “Translate / sync”: only the new key goes to the model.</span>
          </div>
        </Card>
      )}

      {source && (
        <Card title="Phone preview" actions={<LangSelect label="" value={phoneLang} onChange={(v) => setPhoneLang(v as Lang)} />}>
          <PhoneMock bundle={phoneLang === 'en' ? source : bundles[phoneLang]} lang={phoneLang} />
        </Card>
      )}
    </div>
  )
}
