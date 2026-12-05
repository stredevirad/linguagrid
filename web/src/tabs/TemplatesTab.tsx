// Templates tab: reusable templates with {{variables}} (weekly report, maintenance quote, service request form).
// "Localize" translates a template ONCE into every language and stores each version (POST .../localize).
// "Fill" renders a stored version with locale formatting (₹1,25,000, dates, Arabic right-to-left) and NO model call
// (POST .../render) - so it is instant and can run every week. The three samples come from sample_content/ and are
// added to the database at server start.
import { useCallback, useEffect, useMemo, useState } from 'react'
import { api, ApiError, errorText, LANGS, langAttrs, langInfo, type Lang, type RenderResult, type Template } from '../api'
import { Button, Card, DocPreview, downloadBlob, ErrorBox, LangName, Spinner, Working } from '../components/ui'

const NUMERIC = new Set(['number', 'money', 'kwh', 'percent'])
const SAMPLE_NAME = 'Weekly solar health report'

const toStrings = (values: Record<string, string | number>) =>
  Object.fromEntries(Object.entries(values).map(([k, v]) => [k, String(v)]))

export default function TemplatesTab() {
  const [templates, setTemplates] = useState<Template[]>([])
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [values, setValues] = useState<Record<string, string>>({})
  const [lang, setLang] = useState<Lang>('ml')
  const [arabicDigits, setArabicDigits] = useState(false)
  const [rendered, setRendered] = useState<RenderResult | null>(null)
  const [renderMs, setRenderMs] = useState<number | null>(null)
  const [renderError, setRenderError] = useState('')
  const [localizing, setLocalizing] = useState<number | null>(null)
  const [localizeNote, setLocalizeNote] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  const selected = useMemo(() => templates.find((t) => t.id === selectedId) ?? null, [templates, selectedId])

  const select = (t: Template) => {
    setSelectedId(t.id)
    setValues(toStrings(t.sample_values))
    setRendered(null)
    setLocalizeNote('')
  }

  useEffect(() => {
    api
      .listTemplates()
      .then((list) => {
        setTemplates(list)
        if (list.length) {
          const t = list[0]
          setSelectedId(t.id)
          setValues(toStrings(t.sample_values))
        }
      })
      .catch((e) => setError(errorText(e)))
      .finally(() => setLoading(false))
  }, [])

  /** The values as the API expects them: numbers for numeric variables, text otherwise; empty = left out. */
  const typedValues = useCallback(() => {
    const out: Record<string, string | number> = {}
    for (const v of selected?.variables ?? []) {
      const raw = values[v.name]?.trim()
      if (!raw) continue
      const n = Number(raw.replace(/,/g, ''))
      out[v.name] = NUMERIC.has(v.type) && !Number.isNaN(n) ? n : raw
    }
    return out
  }, [selected, values])

  // "Fill": re-render whenever the template, language, values or digit style change (short debounce while typing).
  useEffect(() => {
    if (!selected) return
    let cancelled = false
    const t = setTimeout(async () => {
      const start = performance.now()
      try {
        const r = await api.renderTemplate(selected.id, lang, typedValues(), arabicDigits)
        if (cancelled) return
        setRendered(r)
        setRenderMs(performance.now() - start)
        setRenderError('')
      } catch (e) {
        if (cancelled) return
        setRendered(null)
        setRenderError(
          e instanceof ApiError && e.status === 409
            ? `This template is not localized into ${langInfo(lang).name} yet: press “Localize” first.`
            : errorText(e),
        )
      }
    }, 150)
    return () => {
      cancelled = true
      clearTimeout(t)
    }
  }, [selected, lang, arabicDigits, typedValues])

  const localize = async () => {
    if (!selected) return
    setError('')
    setLocalizeNote('')
    setLocalizing(Date.now())
    const start = Date.now()
    try {
      const r = await api.localizeTemplate(selected.id)
      setTemplates((list) => list.map((t) => (t.id === r.template.id ? r.template : t)))
      const parts = Object.entries(r.targets).map(([l, res]) => {
        const s = res.summary
        return `${l}: ${s.segments} sentences, ${s.from_memory} from memory${s.needs_review ? `, ${s.needs_review} need review` : ''}`
      })
      const issues = Object.values(r.targets).reduce((n, res) => n + res.issues.length, 0)
      setLocalizeNote(`Localized in ${((Date.now() - start) / 1000).toFixed(1)} s · ${parts.join(' · ')}${issues ? ` · ${issues} issues` : ' · 0 issues'}`)
    } catch (e) {
      setError(errorText(e))
    } finally {
      setLocalizing(null)
    }
  }

  const loadSample = () => {
    const t = templates.find((x) => x.name === SAMPLE_NAME) ?? templates[0]
    if (t) select(t)
  }

  const downloadDocx = () => {
    if (!rendered || rendered.body_encoding !== 'base64' || !selected) return
    const bytes = Uint8Array.from(atob(rendered.body), (c) => c.charCodeAt(0))
    downloadBlob(bytes, `${selected.name}.${lang}.docx`, 'application/vnd.openxmlformats-officedocument.wordprocessingml.document')
  }

  return (
    <div className="flex flex-col gap-4">
      <Card
        title="Templates"
        actions={
          <>
            <Button onClick={loadSample} disabled={!templates.length}>
              Load sample
            </Button>
            <Button kind="primary" onClick={localize} disabled={!selected || localizing !== null}>
              Localize into all languages
            </Button>
          </>
        }
      >
        {loading && <Spinner label="Loading templates…" />}
        <div className="flex flex-wrap gap-2">
          {templates.map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => select(t)}
              aria-pressed={t.id === selectedId}
              className={`rounded-lg border px-3 py-2 text-start ${
                t.id === selectedId ? 'border-amber-500 bg-amber-50' : 'border-slate-300 bg-white hover:bg-slate-50'
              }`}
            >
              <div className="font-semibold">{t.name}</div>
              <div className="text-xs text-slate-500">
                {t.kind} · {t.variables.length} variables · localized: {t.localized.length ? t.localized.join(', ') : 'not yet'}
              </div>
            </button>
          ))}
        </div>
        <div className="mt-2 text-sm">
          {localizing !== null && <Working label="Localizing (each sentence once; human memory first)…" since={localizing} />}
          {localizeNote && <p className="text-slate-700">{localizeNote}</p>}
        </div>
      </Card>

      <ErrorBox error={error} />

      {selected && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-[22rem_1fr]">
          <Card title="Fill">
            {selected.variables.length === 0 && <p className="text-sm text-slate-500">This template has no variables.</p>}
            <div className="flex flex-col gap-2">
              {selected.variables.map((v) => (
                <label key={v.name} className="flex flex-col gap-0.5 text-sm font-semibold text-slate-700">
                  <span>
                    {v.name} <span className="font-normal text-slate-400">· {v.type}</span>
                  </span>
                  <input
                    type={v.type === 'date' ? 'date' : 'text'}
                    inputMode={NUMERIC.has(v.type) ? 'decimal' : undefined}
                    value={values[v.name] ?? ''}
                    onChange={(e) => setValues({ ...values, [v.name]: e.target.value })}
                    className="min-h-10 rounded-lg border border-slate-300 px-2 text-base font-normal"
                  />
                </label>
              ))}
            </div>
            <details className="mt-3 text-sm">
              <summary className="cursor-pointer font-semibold text-slate-600">English source</summary>
              <pre className="mt-2 max-h-64 overflow-auto whitespace-pre-wrap rounded bg-slate-50 p-2 text-xs">
                {selected.kind === 'docx' ? '(Word document)' : selected.body}
              </pre>
            </details>
          </Card>

          <Card
            title="Preview"
            actions={
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" className="h-5 w-5 accent-amber-500" checked={arabicDigits} onChange={(e) => setArabicDigits(e.target.checked)} />
                Arabic-Indic digits (٠-٩)
              </label>
            }
          >
            <div className="mb-3 flex flex-wrap gap-2" role="group" aria-label="Render language">
              {LANGS.map((l) => (
                <button
                  key={l.code}
                  type="button"
                  aria-pressed={lang === l.code}
                  onClick={() => setLang(l.code)}
                  className={`min-h-10 rounded-full border px-3 text-sm font-semibold ${
                    lang === l.code ? 'border-amber-500 bg-amber-100 text-amber-900' : 'border-slate-300 bg-white text-slate-600'
                  }`}
                >
                  <span {...langAttrs(l.code)}>{l.native}</span>
                </button>
              ))}
            </div>
            {renderError && <ErrorBox error={renderError} />}
            {rendered && (
              <>
                <p className="mb-2 text-xs text-slate-500">
                  <LangName code={rendered.lang} /> · locale {rendered.locale} · rendered in {renderMs?.toFixed(0)} ms, no model call
                  {rendered.missing.length > 0 && <span className="text-red-700"> · missing: {rendered.missing.join(', ')}</span>}
                </p>
                {rendered.kind === 'docx' ? (
                  <Button onClick={downloadDocx}>Download filled .docx</Button>
                ) : (
                  <div className="rounded-lg border border-slate-200 p-4" dir={rendered.dir} lang={rendered.lang}>
                    <DocPreview kind={rendered.kind} body={rendered.body} lang={rendered.lang} />
                  </div>
                )}
              </>
            )}
          </Card>
        </div>
      )}
    </div>
  )
}
