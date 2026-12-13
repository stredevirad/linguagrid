// Phase 1: proposal localization (engine/proposals.py, /api/proposals/...).
// 1 pick a template, a customer and a language -> 2 "Localize" translates only missing/changed strings and drafts
// missing labels (one model call) -> 3 edit any paragraph or label (saved as approved, never overwritten) ->
// 4 export the variant and the dictionary as two JSON files, import them back -> 5 render for any customer: the
// preview never calls the model (the counter below proves it; "Unload model" frees it and the preview still works).
import { useEffect, useRef, useState } from 'react'
import {
  api,
  ApiError,
  errorText,
  langAttrs,
  langInfo,
  saveBlob,
  type Customer,
  type LocalizeResult,
  type ProposalDictionary,
  type ProposalTemplate,
  type Rendered,
  type Variant,
} from '../api'
import { Button, Card, ErrorBox, Working } from '../components/ui'

const statusStyle: Record<string, string> = {
  approved: 'bg-green-100 text-green-800',
  machine: 'bg-slate-100 text-slate-700',
  draft: 'bg-amber-100 text-amber-800',
  seed: 'bg-blue-100 text-blue-800',
}
const Badge = ({ s }: { s: string }) => <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${statusStyle[s] ?? ''}`}>{s}</span>

function downloadJson(data: unknown, filename: string) {
  // saveBlob: the same download path that works in the desktop window (WebView2) and in a browser
  saveBlob(new Blob([JSON.stringify(data, null, 2) + '\n'], { type: 'application/json' }), filename)
}

let alertBox: (msg: string) => void = () => undefined

function pickJson(onLoad: (data: unknown) => void) {
  const input = document.createElement('input')
  input.type = 'file'
  input.accept = '.json,application/json'
  input.style.display = 'none'
  document.body.appendChild(input) // attached: WebView2 opens the file dialog reliably
  input.onchange = async () => {
    const f = input.files?.[0]
    input.remove()
    if (!f) return
    try {
      onLoad(JSON.parse((await f.text()).replace(/^\uFEFF/, '')))
    } catch {
      alertBox(`${f.name} is not valid JSON.`)
    }
  }
  input.click()
}

function Preview({ r }: { r: Rendered }) {
  return (
    <article {...langAttrs(r.locale)} className="rounded-lg border border-slate-300 bg-white p-6 shadow-sm" data-testid="proposal-preview">
      <h2 className="mb-4 text-2xl font-bold">{r.title}</h2>
      {r.blocks.map((b) =>
        b.type === 'text' ? (
          <p key={b.id} className="mb-3 text-base leading-relaxed">
            {b.text}
          </p>
        ) : b.type === 'table' ? (
          <div key={b.id} className="my-4">
            <h3 className="mb-2 text-lg font-semibold">{b.heading}</h3>
            <table className="w-full border-collapse text-sm">
              <thead>
                <tr className="border-b-2 border-slate-300">
                  {b.columns.map((c, i) => (
                    <th key={i} className={`py-1 pr-2 ${b.numeric[i] ? 'text-right' : 'text-left'}`}>
                      {c}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {b.rows.map((row, i) => (
                  <tr key={i} className="border-b border-slate-100">
                    {row.map((cell, j) => (
                      <td key={j} className={`py-1 pr-2 ${b.numeric[j] ? 'text-right tabular-nums' : ''}`}>
                        {cell}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <table key={b.id} className="my-4 ml-auto text-sm">
            <tbody>
              {b.lines.map((l) => (
                <tr key={l.key} className={l.key === 'total' ? 'border-t-2 border-slate-400 font-bold' : ''}>
                  <td className="py-1 pr-6">{l.label}</td>
                  <td className="py-1 text-right tabular-nums">{l.value}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ),
      )}
    </article>
  )
}

export default function ProposalsTab() {
  const [templates, setTemplates] = useState<ProposalTemplate[]>([])
  const [customers, setCustomers] = useState<Customer[]>([])
  const [locales, setLocales] = useState<string[]>([])
  const [templateId, setTemplateId] = useState('annual_maintenance')
  const [customerId, setCustomerId] = useState('DEMO-C-006')
  const [locale, setLocale] = useState('ml')
  const [variant, setVariant] = useState<Variant | null>(null)
  const [dictionary, setDictionary] = useState<ProposalDictionary | null>(null)
  const [english, setEnglish] = useState<Record<string, Record<string, string>>>({})
  const [rendered, setRendered] = useState<Rendered | null>(null)
  const [renderCalls, setRenderCalls] = useState<number | null>(null)
  const [model, setModel] = useState<string[]>([])
  const [last, setLast] = useState<LocalizeResult | null>(null)
  const [busy, setBusy] = useState<number | null>(null)
  const [err, setErr] = useState('')
  const [note, setNote] = useState('')
  const renderSeq = useRef(0)
  alertBox = setErr

  const refreshLists = () => {
    api.proposalTemplates().then(setTemplates).catch((e) => setErr(errorText(e)))
    api.proposalCustomers().then(setCustomers).catch((e) => setErr(errorText(e)))
  }
  useEffect(() => {
    refreshLists()
    api.englishLabels().then(setEnglish).catch(() => setEnglish({}))
    api
      .packs()
      .then((p) => setLocales(p.packs.filter((x) => x.active && !x.missingAssets.length).map((x) => x.locale)))
      .catch(() => setLocales([]))
    api.model().then((m) => setModel(m.loaded)).catch(() => setModel([]))
  }, [])

  const loadSaved = async () => {
    setVariant(null)
    setDictionary(null)
    if (locale === 'en') return
    try {
      setVariant(await api.variant(templateId, locale))
    } catch {
      setVariant(null) // not localized yet
    }
    api.proposalDictionary(locale).then(setDictionary).catch(() => setDictionary(null))
  }
  useEffect(() => {
    loadSaved()
    setLast(null)
  }, [templateId, locale]) // eslint-disable-line react-hooks/exhaustive-deps

  async function doRender() {
    const seq = ++renderSeq.current
    try {
      const before = (await api.model()).calls ?? 0
      const r = await api.renderProposal(templateId, locale, customerId)
      const m = await api.model()
      if (seq !== renderSeq.current) return
      setRendered(r)
      setRenderCalls((m.calls ?? 0) - before)
      setModel(m.loaded)
      setErr('')
    } catch (e) {
      if (seq !== renderSeq.current) return
      setRendered(null)
      setRenderCalls(null)
      // 409 = this template has no variant in this language yet: the "Not localized yet" card explains it
      if (!(e instanceof ApiError && e.status === 409)) setErr(errorText(e))
    }
  }
  useEffect(() => {
    if (templateId && customerId) doRender()
  }, [templateId, customerId, locale, variant, dictionary]) // eslint-disable-line react-hooks/exhaustive-deps

  async function localize() {
    setBusy(Date.now())
    setErr('')
    setNote('')
    try {
      const r = await api.localizeProposal(templateId, locale)
      setLast(r)
      setVariant(r.variant)
      setDictionary(r.dictionary)
    } catch (e) {
      setErr(errorText(e))
    } finally {
      setBusy(null)
      api.model().then((m) => setModel(m.loaded))
    }
  }

  async function saveString(key: string, text: string) {
    if (!variant || variant.strings[key]?.text === text) return
    try {
      setVariant(await api.editVariant(templateId, locale, key, text))
      setNote(`Saved “${key}” as approved.`)
    } catch (e) {
      setErr(errorText(e))
    }
  }

  async function saveLabel(dict: string, id: string, text: string) {
    if (!dictionary || dictionary.translations[dict]?.[id] === text || !text.trim()) return
    try {
      setDictionary(await api.editLabel(locale, dict, id, text))
      setNote(`Saved label ${dict}.${id} as approved.`)
    } catch (e) {
      setErr(errorText(e))
    }
  }

  const tpl = templates.find((t) => t.templateId === templateId)
  const usedDicts = Object.keys(english).filter((d) => JSON.stringify(tpl ?? {}).includes(`"${d}"`) || d === 'serviceId')

  return (
    <div className="space-y-4">
      <Card title="Phase 1 · Proposal localization">
        <div className="flex flex-wrap items-end gap-3 text-sm">
          <label>
            <span className="block font-semibold">Template</span>
            <select className="rounded border border-slate-300 p-2" value={templateId} onChange={(e) => setTemplateId(e.target.value)}>
              {templates.map((t) => (
                <option key={t.templateId} value={t.templateId}>
                  {t.title}
                </option>
              ))}
            </select>
          </label>
          <label>
            <span className="block font-semibold">Customer</span>
            <select className="rounded border border-slate-300 p-2" value={customerId} onChange={(e) => setCustomerId(e.target.value)}>
              {customers.map((c) => (
                <option key={c.customerId} value={c.customerId}>
                  {c.customerName} · {String(c.plantCapacityKWp ?? '')} kWp {c.hasBattery ? '· battery' : ''}
                </option>
              ))}
            </select>
          </label>
          <label>
            <span className="block font-semibold">Language</span>
            <select className="rounded border border-slate-300 p-2" value={locale} onChange={(e) => setLocale(e.target.value)}>
              {['en', ...locales].map((l) => (
                <option key={l} value={l}>
                  {langInfo(l).name} · {langInfo(l).native}
                </option>
              ))}
            </select>
          </label>
          <Button kind="primary" disabled={locale === 'en' || busy !== null} onClick={localize}>
            {variant ? 'Update translation (only changed blocks)' : 'Localize'}
          </Button>
          {busy !== null ? <Working label="Translating on this laptop…" since={busy} /> : null}
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-2 text-sm">
          <Button kind="ghost" disabled={!variant} onClick={() => variant && downloadJson(variant, `${templateId}.${locale}.variant.json`)}>
            Export variant JSON
          </Button>
          <Button kind="ghost" disabled={!dictionary} onClick={() => dictionary && downloadJson(dictionary, `dictionary.${locale}.json`)}>
            Export dictionary JSON
          </Button>
          <Button
            kind="ghost"
            onClick={() =>
              pickJson(async (d) => {
                try {
                  const v = await api.importVariant(d)
                  setNote(`Imported variant ${v.templateId} / ${v.locale}.`)
                  if (v.templateId === templateId && v.locale === locale) loadSaved()
                } catch (e) {
                  setErr(errorText(e))
                }
              })
            }
          >
            Import variant
          </Button>
          <Button
            kind="ghost"
            onClick={() =>
              pickJson(async (d) => {
                try {
                  const x = await api.importDictionary(d)
                  setNote(`Imported dictionary ${x.locale}.`)
                  if (x.locale === locale) setDictionary(x)
                } catch (e) {
                  setErr(errorText(e))
                }
              })
            }
          >
            Import dictionary
          </Button>
          <Button
            kind="ghost"
            onClick={() =>
              pickJson(async (d) => {
                try {
                  const kind = (d as { templateId?: string }).templateId ? 'templates' : 'customers'
                  const r = await api.importProposalJson(kind, d)
                  setNote(`Imported ${kind.slice(0, -1)} ${r.id}.`)
                  refreshLists()
                } catch (e) {
                  setErr(errorText(e))
                }
              })
            }
          >
            Import template / customer JSON
          </Button>
          <span className="ml-auto text-xs text-slate-500">
            Model in memory: <b>{model.length ? model.join(', ') : 'none'}</b>
          </span>
          <Button
            kind="danger"
            onClick={async () => {
              const m = await api.unloadModel()
              setModel(m.loaded)
              setNote('Model unloaded. Rendering still works: approved proposals never need the model.')
              doRender()
            }}
          >
            Unload model
          </Button>
        </div>
        {last ? (
          <p className="mt-2 text-sm text-slate-600" data-testid="localize-summary">
            Translated {last.translated.length} string(s), reused {last.reused.length}, drafted {last.draftedLabels.length}{' '}
            label(s){last.metrics ? ` · ${Math.round(last.metrics.latencyMs)} ms, ${last.metrics.modelCalls} model call(s)` : ' · no model call'}
          </p>
        ) : null}
        {note ? <p className="mt-2 rounded bg-green-50 p-2 text-sm text-green-800">{note}</p> : null}
        {err ? <ErrorBox error={err} /> : null}
      </Card>

      <div className="grid gap-4 xl:grid-cols-2">
        <div className="space-y-4">
          {locale !== 'en' && variant ? (
            <Card title={`Translations (${langInfo(locale).name}) · edits are saved as approved`}>
              <ul className="space-y-3">
                {Object.entries(variant.strings).map(([key, s]) => (
                  <li key={`${key}:${s.text}`} data-testid={`string-${key}`}>
                    <div className="flex items-center gap-2 text-xs text-slate-500">
                      <code>{key}</code> <Badge s={s.status} />
                    </div>
                    <p className="text-sm text-slate-600">{s.source}</p>
                    <textarea
                      {...langAttrs(locale)}
                      className="mt-1 w-full rounded border border-slate-300 p-2 text-base"
                      rows={Math.min(4, Math.ceil(s.text.length / 60) + 1)}
                      defaultValue={s.text}
                      onBlur={(e) => saveString(key, e.target.value)}
                    />
                    {s.warnings.map((w, i) => (
                      <p key={i} className={`text-xs ${w.severity === 'error' ? 'text-red-700' : 'text-amber-700'}`}>
                        {w.message}
                      </p>
                    ))}
                  </li>
                ))}
              </ul>
            </Card>
          ) : locale !== 'en' ? (
            <Card title="Not localized yet">
              <p className="text-sm text-slate-600">Press “Localize” to translate this template into {langInfo(locale).name}.</p>
            </Card>
          ) : null}
          {locale !== 'en' && dictionary ? (
            <Card title={`Category labels (${langInfo(locale).name}) · by canonical ID`}>
              {usedDicts.map((d) => (
                <div key={d} className="mb-3">
                  <h4 className="text-sm font-semibold">{d}</h4>
                  <table className="w-full text-sm">
                    <tbody>
                      {Object.entries(english[d] ?? {}).map(([id, en]) => {
                        const status = dictionary.status?.[`${d}.${id}`] ?? (dictionary.translations[d]?.[id] ? 'seed' : 'missing')
                        return (
                          <tr key={`${id}:${dictionary.translations[d]?.[id] ?? ''}`} className="border-b border-slate-100">
                            <td className="w-1/3 py-1 text-slate-600">
                              <code className="text-xs">{id}</code> · {en}
                            </td>
                            <td>
                              <input
                                {...langAttrs(locale)}
                                className="w-full rounded border border-slate-200 p-1 text-base"
                                defaultValue={dictionary.translations[d]?.[id] ?? ''}
                                placeholder="(missing - Localize drafts it)"
                                onBlur={(e) => saveLabel(d, id, e.target.value)}
                              />
                            </td>
                            <td className="w-20 text-right">
                              <Badge s={status} />
                            </td>
                          </tr>
                        )
                      })}
                    </tbody>
                  </table>
                </div>
              ))}
            </Card>
          ) : null}
        </div>

        <div className="space-y-2">
          <p className="text-sm text-slate-600" data-testid="render-calls">
            Preview for <b>{customerId}</b> in <b>{langInfo(locale).name}</b>
            {renderCalls !== null ? (
              <span className={renderCalls === 0 ? 'text-green-700' : 'text-red-700'}> · {renderCalls} model calls to render</span>
            ) : null}
            {rendered?.variantStatus ? (
              <span> · {Object.entries(rendered.variantStatus).map(([k, v]) => `${v} ${k}`).join(', ')}</span>
            ) : null}
          </p>
          {rendered?.issues.map((i, k) => (
            <p
              key={k}
              data-testid={`render-issue:${i.type}`}
              className={`rounded p-2 text-xs ${i.severity === 'info' ? 'bg-slate-100 text-slate-700' : 'bg-amber-50 text-amber-900'}`}
            >
              {i.severity === 'info' ? 'Note: ' : ''}
              {i.message}
            </p>
          ))}
          {rendered ? <Preview r={rendered} /> : null}
        </div>
      </div>
    </div>
  )
}
