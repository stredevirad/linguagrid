// App UI strings tab: an i18next / React Native bundle (sample_content/field_app.en.json) as a grid of
// keys x languages. "Translate / sync" sends the English bundle to POST /api/localize/json: only new or changed
// keys go to the model (incremental sync), the rest are reused from the saved bundle. Clicking a cell edits it:
// PUT /api/bundles/{lang} updates the stored bundle AND writes a human translation-memory entry.
// The phone mock shows the app in any language (Arabic right-to-left); "Export" downloads one language's JSON.
import { useEffect, useMemo, useState } from 'react'
import { api, errorText, langAttrs, LANGS, TARGETS, type Lang, type LocalizeJsonResult } from '../api'
import { getPath, PhoneMock } from '../components/PhoneMock'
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
  const [packNote, setPackNote] = useState('')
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
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <Button
              title="Writes every localized bundle and template as static JSON for the phone (no model call)"
              onClick={async () => {
                setPackNote('Exporting…')
                try {
                  const r = await api.exportPhonePack()
                  setPackNote(
                    r
                      ? `Phone pack ready: ${r.bundles} bundles, ${r.templates} templates (build ${r.build}). Start PhoneServer.bat.`
                      : 'Only in the desktop app (LinguaGrid.bat). Or run scripts/export_phone_pack.py.',
                  )
                } catch (e) {
                  setPackNote(errorText(e))
                }
              }}
            >
              Export phone pack
            </Button>
            {packNote && <span className="text-xs text-slate-600">{packNote}</span>}
          </div>
        </Card>
      )}
    </div>
  )
}
