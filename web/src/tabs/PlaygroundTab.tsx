// Phase 2 playground: free text in, translation out, with the domain context switched OFF and ON side by side
// (optionally also the bare model), measured latency per run, and every safeguard warning next to its sentence with
// two explicit actions: edit the sentence, or use the source text for it. Calls POST /api/v2/translate
// (engine/api.py translate()). Nothing here is cached: each run goes through the model.
import { useEffect, useMemo, useRef, useState } from 'react'
import {
  api,
  DOMAINS,
  errorText,
  langAttrs,
  langInfo,
  saveBlob,
  type ChunkResult,
  type Domain,
  type EvalSample,
  type V2Context,
  type V2Result,
  type V2Segment,
  type V2Warning,
} from '../api'
import { Button, Card, ErrorBox, Working } from '../components/ui'

type Column = 'off' | 'on' | 'base'
const COLUMN_TITLE: Record<Column, string> = {
  base: 'Baseline (raw model)',
  off: 'LinguaGrid · context OFF',
  on: 'LinguaGrid · context ON',
}

const sevStyle = {
  error: 'border-red-300 bg-red-50 text-red-900',
  warning: 'border-amber-300 bg-amber-50 text-amber-900',
  info: 'border-slate-200 bg-slate-50 text-slate-700',
}

function rebuild(result: V2Result, texts: string[]): string {
  const seps = result.separators ?? []
  if (seps.length !== texts.length + 1) return texts.join(' ')
  return texts.map((t, i) => seps[i] + t).join('') + seps[texts.length]
}

function Metrics({ r }: { r: V2Result }) {
  const m = r.metrics
  return (
    <p className="text-xs text-slate-500" data-testid="metrics">
      <b className="text-slate-800">{Math.round(m.latencyMs)} ms</b> end-to-end · model {Math.round(m.inferenceMs)} ms ·
      pre {Math.round(m.preprocessMs)} · post {Math.round(m.postprocessMs)} · {m.segments} sentence(s) · {m.modelCalls}{' '}
      model call(s){m.retries ? ` · ${m.retries} retry` : ''}
      {m.autoRepaired ? <span className="font-semibold text-green-700"> · {m.autoRepaired} sentence(s) auto-repaired</span> : null} · uncached
      {m.coldStart ? <span className="text-amber-700"> · includes model load (first run)</span> : null}
    </p>
  )
}

function WarningLine({ w, onEdit, onSource }: { w: V2Warning; onEdit?: () => void; onSource?: () => void }) {
  const repaired = w.type === 'auto_repaired'
  return (
    <div
      className={`mt-1 flex flex-wrap items-center gap-2 rounded border px-2 py-1 text-xs ${
        repaired ? 'border-green-300 bg-green-50 text-green-900' : sevStyle[w.severity]
      }`}
      data-testid={repaired ? 'auto-repaired' : undefined}
    >
      <span className="font-bold uppercase">{repaired ? 'auto-repaired' : w.severity === 'info' ? 'note' : w.severity}</span>
      <span>{w.message}</span>
      {w.severity !== 'info' && onEdit ? (
        <span className="ml-auto flex gap-1">
          <button className="rounded border border-current px-1.5 py-0.5 font-semibold" onClick={onEdit}>
            Edit
          </button>
          <button className="rounded border border-current px-1.5 py-0.5 font-semibold" onClick={onSource}>
            Use source text for this sentence
          </button>
        </span>
      ) : null}
    </div>
  )
}

function SegmentView({
  seg,
  lang,
  srcLang,
  override,
  editable,
  onChange,
}: {
  seg: V2Segment
  lang: string
  srcLang: string
  override?: { text: string; how: 'edited' | 'source' }
  editable: boolean
  onChange: (v: { text: string; how: 'edited' | 'source' } | undefined) => void
}) {
  const [editing, setEditing] = useState(false)
  const shown = override?.text ?? seg.text
  const showLang = override?.how === 'source' ? srcLang : lang
  return (
    <li className="border-b border-slate-100 py-2 last:border-0">
      {editing ? (
        <textarea
          {...langAttrs(lang)}
          className="w-full rounded border border-slate-300 p-2 text-base"
          rows={2}
          defaultValue={shown}
          autoFocus
          onBlur={(e) => {
            setEditing(false)
            onChange(e.target.value === seg.text ? undefined : { text: e.target.value, how: 'edited' })
          }}
        />
      ) : (
        <p {...langAttrs(showLang)} className="text-base leading-relaxed">
          {shown}
        </p>
      )}
      {override ? (
        <p className="text-xs font-semibold text-blue-700">
          {override.how === 'source' ? 'Using the source text for this sentence (fallback)' : 'Edited by you'} ·{' '}
          <button className="underline" onClick={() => onChange(undefined)}>
            undo
          </button>
        </p>
      ) : null}
      {seg.contextApplied?.length ? (
        <p className="mt-1 flex flex-wrap gap-1 text-xs">
          {seg.contextApplied.map((a, i) => (
            <span key={i} className="rounded-full bg-green-100 px-2 py-0.5 text-green-900" title={a.sense}>
              {a.from} → {a.to} ({a.origin})
            </span>
          ))}
        </p>
      ) : null}
      {!override &&
        seg.warnings.map((w, i) => (
          <WarningLine
            key={i}
            w={w}
            onEdit={editable ? () => setEditing(true) : undefined}
            onSource={editable ? () => onChange({ text: seg.source, how: 'source' }) : undefined}
          />
        ))}
    </li>
  )
}

function ResultColumn({
  kind,
  result,
  lang,
  srcLang,
}: {
  kind: Column
  result: V2Result
  lang: string
  srcLang: string
}) {
  const [overrides, setOverrides] = useState<Record<number, { text: string; how: 'edited' | 'source' }>>({})
  useEffect(() => setOverrides({}), [result])
  const editable = kind !== 'base'
  const finalText = useMemo(
    () => rebuild(result, result.segments.map((s, i) => overrides[i]?.text ?? s.text)),
    [result, overrides],
  )
  const errors = result.warnings.filter((w) => w.severity === 'error').length
  const warns = result.warnings.filter((w) => w.severity === 'warning').length
  return (
    <div className="min-w-0 flex-1 rounded-lg border border-slate-200 p-3" data-testid={`col-${kind}`}>
      <h3 className="mb-1 flex flex-wrap items-center gap-2 text-sm font-bold text-slate-700">
        {COLUMN_TITLE[kind]}
        <span className={`rounded-full px-2 py-0.5 text-xs ${errors ? 'bg-red-100 text-red-800' : 'bg-green-100 text-green-800'}`}>
          {errors} error(s){warns ? ` · ${warns} warning(s)` : ''}
        </span>
      </h3>
      <Metrics r={result} />
      {kind === 'base' ? (
        <p className="mt-1 text-xs text-slate-500">Bare model: no protection, no context, no post-fixes. Safeguards only report.</p>
      ) : null}
      <ul className="mt-2">
        {result.segments.map((seg, i) => (
          <SegmentView
            key={i}
            seg={seg}
            lang={lang}
            srcLang={srcLang}
            override={overrides[i]}
            editable={editable}
            onChange={(v) =>
              setOverrides((o) => {
                const n = { ...o }
                if (v) n[i] = v
                else delete n[i]
                return n
              })
            }
          />
        ))}
      </ul>
      {editable ? (
        <div className="mt-2 flex gap-2">
          {navigator.clipboard ? (
            <Button kind="ghost" onClick={() => navigator.clipboard.writeText(finalText).catch(() => undefined)}>
              Copy text
            </Button>
          ) : null}
          <Button
            kind="ghost"
            onClick={() => saveBlob(new Blob([finalText], { type: 'text/plain;charset=utf-8' }), `translation.${lang}.txt`)}
          >
            Save .txt
          </Button>
        </div>
      ) : null}
    </div>
  )
}

/** Optional chunk mode: feeds the kit's optional_chunks.json fragments in order; sentences come back as soon as each
 * is complete (numbers, signs and IDs cut across fragments are buffered). */
function ChunkPanel({ tgt }: { tgt: string }) {
  const [res, setRes] = useState<ChunkResult | null>(null)
  const [fragments, setFragments] = useState<string[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const go = async () => {
    setBusy(true)
    setError('')
    try {
      const sample = await api.chunkSample()
      setFragments(sample.chunks)
      setRes(await api.translateChunks({ ...sample, targetLanguage: tgt }))
    } catch (e) {
      setError(errorText(e))
    } finally {
      setBusy(false)
    }
  }
  return (
    <Card>
      <div className="flex flex-wrap items-center gap-3">
        <h3 className="font-semibold">Chunk mode (optional)</h3>
        <span data-testid="chunk-run">
          <Button onClick={go} disabled={busy || !tgt}>
            Run the kit's chunk sample → {tgt}
          </Button>
        </span>
        {busy ? <span className="text-sm text-slate-500">Translating…</span> : null}
      </div>
      {error ? <ErrorBox error={error} /> : null}
      {res ? (
        <div className="mt-2 space-y-1 text-sm" data-testid="chunk-result">
          <p className="text-xs text-slate-500">
            Fragments: {fragments.map((f) => `“${f}”`).join(' · ')}
          </p>
          <p className="text-xs text-slate-600" data-testid="chunk-metrics">
            {res.metrics.segments} sentence(s) from {res.metrics.fragments} fragments · first sentence translated{' '}
            {res.metrics.timeToFirstSegmentMs} ms after the first fragment (fed back to back) · with the kit's{' '}
            {res.metrics.intervalMs} ms between fragments it would be ready at {res.metrics.simulatedFirstSegmentAtMs} ms ·
            uncached
          </p>
          {res.segments.map((s) => (
            <div key={s.index} className="rounded border border-slate-200 p-2" data-testid="chunk-segment">
              <div className="text-xs text-slate-500">
                #{s.index + 1} · complete after fragment {s.completedByFragment} · {s.translateMs} ms · ready at{' '}
                {s.readyAtMs} ms
              </div>
              <div className="text-slate-500">{s.source}</div>
              <div lang={tgt}>{s.text}</div>
              {s.warnings.filter((w) => w.severity !== 'info').map((w, k) => (
                <WarningLine key={k} w={w} />
              ))}
            </div>
          ))}
        </div>
      ) : null}
    </Card>
  )
}

export default function PlaygroundTab() {
  const [installed, setInstalled] = useState<string[]>([])
  const [unavailable, setUnavailable] = useState<{ locale: string; why: string }[]>([])
  const [src, setSrc] = useState('en')
  const [tgt, setTgt] = useState('ml')
  const [text, setText] = useState('')
  const [domain, setDomain] = useState<Domain | ''>('solar')
  const [hint, setHint] = useState('')
  const [protectedTerms, setProtectedTerms] = useState('')
  const [compare, setCompare] = useState(true)
  const [baseline, setBaseline] = useState(false)
  const [samples, setSamples] = useState<EvalSample[]>([])
  const [results, setResults] = useState<Partial<Record<Column, V2Result>>>({})
  const [busy, setBusy] = useState<number | null>(null)
  const [error, setError] = useState('')
  const fileRef = useRef<HTMLInputElement>(null)

  const loadPacks = () =>
    api
      .packs()
      .then((p) => {
        setInstalled(p.packs.filter((x) => x.active && !x.missingAssets.length).map((x) => x.locale))
        setUnavailable(
          p.packs
            .filter((x) => !(x.active && !x.missingAssets.length))
            .map((x) => ({
              locale: x.locale,
              why: !x.installed ? 'not installed' : x.missingAssets.length ? 'model files missing' : 'inactive',
            })),
        )
      })
      .catch(() => setInstalled([]))
  useEffect(() => {
    loadPacks()
    api.samples().then(setSamples).catch(() => setSamples([]))
    const onFocus = () => loadPacks()
    window.addEventListener('focus', onFocus)
    return () => window.removeEventListener('focus', onFocus)
  }, [])

  const regional = installed
  const srcOptions = ['en', ...regional]
  const tgtOptions = src === 'en' ? regional : ['en']
  useEffect(() => {
    if (!tgtOptions.includes(tgt)) setTgt(tgtOptions[0] ?? '')
  }, [src, installed.join(',')]) // eslint-disable-line react-hooks/exhaustive-deps

  const context: V2Context | null = domain || hint || protectedTerms.trim()
    ? {
        domain: domain || null,
        hint: hint.trim() || undefined,
        protectedTerms: protectedTerms.split(/[,\n]/).map((t) => t.trim()).filter(Boolean),
      }
    : null

  async function run() {
    if (!text.trim() || !tgt) return
    setBusy(Date.now())
    setError('')
    setResults({})
    try {
      const on = await api.translateV2(text, src, tgt, context)
      setResults({ on })
      const next: Partial<Record<Column, V2Result>> = { on }
      if (compare) {
        // context OFF keeps the user's protected terms (they are not "context" in the sense of a domain)
        const off = await api.translateV2(text, src, tgt, context?.protectedTerms?.length ? { protectedTerms: context.protectedTerms } : null)
        next.off = off
        setResults({ ...next })
      }
      if (baseline) {
        next.base = await api.translateV2(text, src, tgt, context, true)
        setResults({ ...next })
      }
    } catch (e) {
      setError(errorText(e))
    } finally {
      setBusy(null)
    }
  }

  function loadSample(s: EvalSample, ctx?: V2Context) {
    const lang = s.texts[src] ? src : 'en'
    if (lang !== src) setSrc(lang)
    setText(s.texts[lang] ?? '')
    const c = ctx ?? s.context
    setDomain((c.domain as Domain) ?? '')
    setHint(c.hint ?? '')
    setProtectedTerms((c.protectedTerms ?? []).join(', '))
    setResults({})
  }

  async function importTxt(file: File) {
    const raw = await file.text() // UTF-8
    setText(raw.replace(/^\uFEFF/, ''))
    setResults({})
  }

  const cols: Column[] = [...(baseline ? (['base'] as Column[]) : []), ...(compare ? (['off'] as Column[]) : []), 'on']

  return (
    <div className="space-y-4">
      <Card title="Phase 2 · Context-aware translation playground">
        {installed.length === 0 ? (
          <p className="mb-2 rounded bg-red-50 p-2 text-sm text-red-800">
            No language pack is active. Install or activate one in the Packs tab.
          </p>
        ) : null}
        {unavailable.length ? (
          <p className="mb-2 rounded bg-amber-50 p-2 text-sm text-amber-900" data-testid="packs-unavailable">
            {unavailable.map((u) => `${langInfo(u.locale).name} (${u.locale}): pack ${u.why}`).join(' · ')}. Install or
            activate it in the Packs tab to translate to and from that language.
          </p>
        ) : null}
        <div className="flex flex-wrap items-end gap-3">
          <label className="text-sm">
            <span className="block font-semibold">From</span>
            <select className="rounded border border-slate-300 p-2" value={src} onChange={(e) => setSrc(e.target.value)}>
              {srcOptions.map((c) => (
                <option key={c} value={c}>
                  {langInfo(c).name} · {langInfo(c).native}
                </option>
              ))}
            </select>
          </label>
          <Button
            kind="ghost"
            title="Swap direction"
            onClick={() => {
              if (src === 'en') {
                setSrc(tgt)
                setTgt('en')
              } else {
                setTgt(src)
                setSrc('en')
              }
              setResults({})
            }}
          >
            ⇄
          </Button>
          <label className="text-sm">
            <span className="block font-semibold">To</span>
            <select className="rounded border border-slate-300 p-2" value={tgt} onChange={(e) => setTgt(e.target.value)}>
              {tgtOptions.map((c) => (
                <option key={c} value={c}>
                  {langInfo(c).name} · {langInfo(c).native}
                </option>
              ))}
            </select>
          </label>
          <label className="text-sm">
            <span className="block font-semibold">Domain</span>
            <select
              className="rounded border border-slate-300 p-2"
              value={domain}
              onChange={(e) => setDomain(e.target.value as Domain | '')}
            >
              <option value="">(no context)</option>
              {DOMAINS.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.label}
                </option>
              ))}
            </select>
          </label>
          <label className="text-sm">
            <span className="block font-semibold">Hint</span>
            <input
              className="w-44 rounded border border-slate-300 p-2"
              placeholder="e.g. sewing instructions"
              value={hint}
              onChange={(e) => setHint(e.target.value)}
            />
          </label>
          <label className="min-w-56 flex-1 text-sm">
            <span className="block font-semibold">Protected terms (comma-separated)</span>
            <input
              className="w-full rounded border border-slate-300 p-2"
              placeholder="INV-03, DEMO-PV-1001, E-21"
              value={protectedTerms}
              onChange={(e) => setProtectedTerms(e.target.value)}
            />
          </label>
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-2 text-sm">
          <span className="font-semibold text-slate-600">Evaluation texts:</span>
          {samples.map((s) => (
            <Button key={s.id} kind="secondary" onClick={() => loadSample(s)} title={s.title}>
              {s.id}
            </Button>
          ))}
          {samples
            .filter((s) => s.alternateContexts.length)
            .flatMap((s) =>
              s.alternateContexts.map((c, i) => (
                <Button key={`${s.id}-${i}`} kind="ghost" onClick={() => loadSample(s, c)}>
                  {s.id}: {c.domain}
                  {c.hint ? ` + “${c.hint}”` : ''}
                </Button>
              )),
            )}
          <input
            ref={fileRef}
            type="file"
            accept=".txt,text/plain"
            hidden
            onChange={(e) => e.target.files?.[0] && importTxt(e.target.files[0])}
          />
          <Button kind="ghost" onClick={() => fileRef.current?.click()}>
            Import .txt (UTF-8)
          </Button>
        </div>

        <textarea
          {...langAttrs(src)}
          className="mt-3 w-full rounded-lg border border-slate-300 p-3 text-base"
          rows={5}
          placeholder="Paste text to translate…"
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        <div className="mt-2 flex flex-wrap items-center gap-4">
          <Button kind="primary" onClick={run} disabled={!text.trim() || !tgt || busy !== null}>
            Translate
          </Button>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={compare} onChange={(e) => setCompare(e.target.checked)} />
            Compare context OFF vs ON
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={baseline} onChange={(e) => setBaseline(e.target.checked)} />
            Baseline (raw model)
          </label>
          {busy !== null ? <Working label="Translating on this laptop…" since={busy} /> : null}
        </div>
        {error ? <ErrorBox error={error} /> : null}
      </Card>

      {results.on ? (
        <div className="flex flex-col gap-3 lg:flex-row">
          {cols.map((c) =>
            results[c] ? <ResultColumn key={c} kind={c} result={results[c]!} lang={tgt} srcLang={src} /> : null,
          )}
        </div>
      ) : null}
      {tgt && src === 'en' ? <ChunkPanel tgt={tgt} /> : null}
      {results.on?.context?.senses?.length ? (
        <p className="text-xs text-slate-500">
          Context used: {results.on.context.domain ?? 'none'}
          {results.on.context.hint ? ` + hint “${results.on.context.hint}”` : ''} · sense rules available:{' '}
          {results.on.context.senses.map((s) => `${s.term} → ${s.rewrite}`).join(' · ')} (edit them in the Packs tab)
        </p>
      ) : null}
    </div>
  )
}
