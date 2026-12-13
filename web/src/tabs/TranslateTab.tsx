// Translate tab: text box, source auto-detect, target languages, per-segment badges and confidence.
// "Compare" shows three columns per language: Raw model (mode=raw) · Glossary off (mode=no_glossary) ·
// LinguaGrid (mode=full). raw and no_glossary never read or write the translation memory, so the comparison is
// live every time.
import { useState } from 'react'
import { api, errorText, LANGS, langAttrs, TARGETS, type Lang, type Mode, type TranslateResult } from '../api'
import { TRANSLATE_SENTENCES } from '../lib/samples'
import { Button, Card, ErrorBox, LangChips, LangName, LangSelect, SegmentList, Working } from '../components/ui'

const COLUMNS: { mode: Mode; title: string; note: string }[] = [
  { mode: 'raw', title: 'Raw model', note: 'the bare model' },
  { mode: 'no_glossary', title: 'Glossary off', note: 'tokens protected, no glossary or memory' },
  { mode: 'full', title: 'LinguaGrid', note: 'glossary + memory + checks' },
]

const ALL = '__all__'
// DEMO.md step 2: the {{customer}} sentence.
const DEFAULT_SAMPLE = TRANSLATE_SENTENCES.find((s) => s.includes('{{customer}}')) ?? TRANSLATE_SENTENCES[0]

export default function TranslateTab() {
  const [text, setText] = useState('')
  const [sample, setSample] = useState(DEFAULT_SAMPLE)
  const [source, setSource] = useState<Lang | 'auto'>('auto')
  const [targets, setTargets] = useState<Lang[]>(TARGETS)
  const [compare, setCompare] = useState(false)
  const [confidence, setConfidence] = useState(false)
  const [results, setResults] = useState<Partial<Record<Mode, TranslateResult>>>({})
  const [busy, setBusy] = useState<{ label: string; since: number } | null>(null)
  const [error, setError] = useState('')
  const [took, setTook] = useState<number | null>(null)

  const targetOptions = LANGS.map((l) => l.code).filter((c) => c !== source)

  const run = async () => {
    setError('')
    setResults({})
    setTook(null)
    const since = Date.now()
    const tgts = targets.filter((t) => t !== source)
    const modes: Mode[] = compare ? ['raw', 'no_glossary', 'full'] : ['full']
    try {
      for (const mode of modes) {
        setBusy({ label: `Translating (${COLUMNS.find((c) => c.mode === mode)!.title})…`, since })
        const r = await api.translate(text, source, tgts, mode, confidence && mode === 'full')
        setResults((prev) => ({ ...prev, [mode]: r }))
      }
      setTook((Date.now() - since) / 1000)
    } catch (e) {
      setError(errorText(e))
    } finally {
      setBusy(null)
    }
  }

  const loadSample = () => {
    setText(sample === ALL ? TRANSLATE_SENTENCES.join('\n') : sample)
    setSource('en')
    setResults({})
  }

  const detected = results.full?.source ?? results.raw?.source
  const shownLangs = Object.keys(results.full?.targets ?? results.raw?.targets ?? {})

  return (
    <div className="flex flex-col gap-4">
      <Card
        title="Translate"
        actions={
          <>
            <select
              aria-label="Sample sentence"
              value={sample}
              onChange={(e) => setSample(e.target.value)}
              className="min-h-10 max-w-[16rem] rounded-lg border border-slate-300 bg-white px-2 text-sm"
            >
              {TRANSLATE_SENTENCES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
              <option value={ALL}>All {TRANSLATE_SENTENCES.length} demo sentences</option>
            </select>
            <Button onClick={loadSample}>Load sample</Button>
          </>
        }
      >
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          rows={4}
          placeholder="Type or paste text in any of the six languages…"
          className="w-full rounded-lg border border-slate-300 p-3 text-lg leading-relaxed focus:border-amber-500 focus:outline-none"
          {...(source !== 'auto' ? langAttrs(source) : { dir: 'auto' })}
        />
        <div className="mt-3 flex flex-wrap items-end gap-4">
          <LangSelect label="From" value={source} withAuto onChange={(v) => setSource(v as Lang | 'auto')} />
          <div className="flex flex-col gap-1">
            <span className="text-sm font-semibold text-slate-700">To</span>
            <LangChips value={targets.filter((t) => t !== source)} onChange={setTargets} options={targetOptions as Lang[]} />
          </div>
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-4">
          <label className="flex items-center gap-2 text-base font-semibold">
            <input type="checkbox" className="h-5 w-5 accent-amber-500" checked={compare} onChange={(e) => setCompare(e.target.checked)} />
            Compare (Raw · Glossary off · LinguaGrid)
          </label>
          <label className="flex items-center gap-2 text-sm" title="Back-translates every sentence: about twice as slow">
            <input type="checkbox" className="h-5 w-5 accent-amber-500" checked={confidence} onChange={(e) => setConfidence(e.target.checked)} />
            Confidence score
          </label>
          <Button kind="primary" onClick={run} disabled={!text.trim() || !targets.filter((t) => t !== source).length || !!busy}>
            Translate
          </Button>
          {busy && <Working label={busy.label} since={busy.since} />}
          {took !== null && !busy && <span className="text-sm text-slate-500">done in {took.toFixed(1)} s</span>}
        </div>
        {detected && source === 'auto' && (
          <p className="mt-2 text-sm text-slate-600">
            Detected: <LangName code={detected} />
          </p>
        )}
      </Card>

      <ErrorBox error={error} />

      {shownLangs.length > 0 && (
        <p className="flex flex-wrap gap-3 text-xs text-slate-600">
          <span>
            <mark className="token">{'{{token}}'}</mark> protected token
          </span>
          <span className="border-l-4 border-amber-400 bg-amber-50 px-1">amber = split fallback</span>
          <span className="border-l-4 border-red-400 bg-red-50 px-1">red = needs review</span>
        </p>
      )}

      {shownLangs.map((lang) => (
        <Card key={lang} title={<LangName code={lang} />}>
          {compare ? (
            <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
              {COLUMNS.map((col) => (
                <div
                  key={col.mode}
                  className={`rounded-lg border p-2 ${col.mode === 'full' ? 'border-amber-400 bg-amber-50/40' : 'border-slate-200'}`}
                >
                  <div className="mb-1 text-sm font-bold">
                    {col.title} <span className="font-normal text-slate-500">· {col.note}</span>
                  </div>
                  {results[col.mode]?.targets[lang] ? (
                    <SegmentList segments={results[col.mode]!.targets[lang].segments} lang={lang} />
                  ) : (
                    <span className="text-sm text-slate-400">waiting…</span>
                  )}
                </div>
              ))}
            </div>
          ) : (
            results.full?.targets[lang] && <SegmentList segments={results.full.targets[lang].segments} lang={lang} showSource />
          )}
        </Card>
      ))}
    </div>
  )
}
