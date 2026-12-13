// Documents tab: upload a Word (.docx), HTML or Markdown file and download translated copies with the formatting
// kept (bold, tables, headings, tags). POST /api/documents starts a background job; the tab polls
// GET /api/documents/{job_id} once a second and shows a before/after preview per language.
import { useEffect, useRef, useState } from 'react'
import { api, downloadFile, errorText, langAttrs, saveBlob, TARGETS, type DocJob, type Lang } from '../api'
import { DOCUMENT_SAMPLES, sampleFile } from '../lib/samples'
import { Button, Card, DocPreview, ErrorBox, LangChips, LangName, LangSelect, Working } from '../components/ui'

const KIND_OF: Record<string, 'html' | 'markdown' | 'docx'> = {
  '.html': 'html',
  '.htm': 'html',
  '.md': 'markdown',
  '.markdown': 'markdown',
  '.docx': 'docx',
}
const kindOf = (name: string) => KIND_OF[name.slice(name.lastIndexOf('.')).toLowerCase()]

/** Before/after for one side: formatted for HTML/Markdown, paragraph lines for Word. */
function Side({ kind, text, lines, lang }: { kind: 'html' | 'markdown' | 'docx'; text?: string; lines?: string[] | null; lang: string }) {
  if (kind !== 'docx' && text !== undefined) return <DocPreview kind={kind} body={text} lang={lang} />
  return (
    <div className="flex flex-col gap-1 text-base leading-relaxed" {...langAttrs(lang)}>
      {(lines ?? []).map((l, i) => (
        <p key={i}>{l}</p>
      ))}
    </div>
  )
}

export default function DocumentsTab() {
  const [file, setFile] = useState<File | null>(null)
  const [sourceText, setSourceText] = useState<string | undefined>()
  const [source, setSource] = useState<Lang | 'auto'>('en')
  const [targets, setTargets] = useState<Lang[]>(['ml', 'ar'])
  const [job, setJob] = useState<DocJob | null>(null)
  const [results, setResults] = useState<Record<string, string>>({}) // translated HTML/Markdown text per language
  const [view, setView] = useState<Lang>('ml')
  const [started, setStarted] = useState<number | null>(null)
  const [error, setError] = useState('')
  const inputRef = useRef<HTMLInputElement>(null)

  const choose = async (f: File | null) => {
    setFile(f)
    setJob(null)
    setResults({})
    setError('')
    setSourceText(f && kindOf(f.name) !== 'docx' ? await f.text() : undefined)
  }

  const loadSample = async (i: number) => {
    try {
      await choose(await sampleFile(DOCUMENT_SAMPLES[i]))
      setSource('en')
    } catch (e) {
      setError(errorText(e))
    }
  }

  const start = async () => {
    if (!file) return
    setError('')
    setJob(null)
    setResults({})
    setView(targets[0])
    try {
      const { job_id } = await api.uploadDocument(file, targets, source)
      setStarted(Date.now())
      setJob(await api.documentStatus(job_id))
    } catch (e) {
      setError(errorText(e))
    }
  }

  // Poll the job once a second until it is done or failed; fetch each finished HTML/Markdown copy for the preview.
  useEffect(() => {
    if (!job || job.status === 'done' || job.status === 'error') {
      if (job) setStarted(null)
      return
    }
    const t = setTimeout(async () => {
      try {
        setJob(await api.documentStatus(job.job_id))
      } catch (e) {
        setError(errorText(e))
        setStarted(null)
      }
    }, 1000)
    return () => clearTimeout(t)
  }, [job])

  useEffect(() => {
    if (!job || job.kind === 'docx') return
    for (const [lang, r] of Object.entries(job.results)) {
      if (r.status === 'done' && r.download_url && results[lang] === undefined) {
        downloadFile(r.download_url)
          .then(({ blob }) => blob.text())
          .then((text) => setResults((prev) => ({ ...prev, [lang]: text })))
          .catch(() => {})
      }
    }
  }, [job, results])

  const kind = file ? kindOf(file.name) : undefined
  const viewResult = job?.results[view]

  return (
    <div className="flex flex-col gap-4">
      <Card title="Documents">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-sm font-semibold text-slate-700">Load sample:</span>
          {DOCUMENT_SAMPLES.map((s, i) => (
            <Button key={s.filename} onClick={() => loadSample(i)}>
              {s.filename}
            </Button>
          ))}
        </div>
        <div className="mt-3 flex flex-wrap items-center gap-3">
          <input
            ref={inputRef}
            type="file"
            accept=".docx,.html,.htm,.md,.markdown"
            onChange={(e) => choose(e.target.files?.[0] ?? null)}
            className="text-sm file:mr-3 file:min-h-10 file:rounded-lg file:border file:border-slate-300 file:bg-white file:px-3 file:font-semibold"
          />
          {file && (
            <span className="text-sm text-slate-700">
              Selected: <b>{file.name}</b> ({(file.size / 1024).toFixed(1)} KB)
            </span>
          )}
        </div>
        <div className="mt-3 flex flex-wrap items-end gap-4">
          <LangSelect label="From" value={source} withAuto onChange={(v) => setSource(v as Lang | 'auto')} />
          <div className="flex flex-col gap-1">
            <span className="text-sm font-semibold text-slate-700">To</span>
            <LangChips value={targets} onChange={setTargets} options={TARGETS} />
          </div>
          <Button kind="primary" onClick={start} disabled={!file || !kind || !targets.length || started !== null}>
            Translate document
          </Button>
          {started !== null && <Working label={`Translating ${job ? `(${job.status})` : ''}…`} since={started} />}
        </div>
        {file && !kind && <p className="mt-2 text-sm text-red-700">Use a .docx, .html or .md file.</p>}
      </Card>

      <ErrorBox error={error || (job?.status === 'error' ? `The document could not be translated: ${job.error}` : '')} />

      {job && (
        <Card title="Translated copies">
          <ul className="flex flex-col gap-2">
            {Object.entries(job.results).map(([lang, r]) => (
              <li key={lang} className="flex flex-wrap items-center gap-3 text-sm">
                <span className="w-40">
                  <LangName code={lang} />
                </span>
                <span className="text-slate-500">{r.status}</span>
                {r.summary && (
                  <span className="text-slate-600">
                    {r.summary.segments} sentences · {r.summary.from_memory} from memory
                    {r.summary.fallback_split > 0 && <span className="text-amber-700"> · {r.summary.fallback_split} split</span>}
                    {r.summary.needs_review > 0 && <span className="text-red-700"> · {r.summary.needs_review} need review</span>}
                  </span>
                )}
                {r.download_url && (
                  <button
                    type="button"
                    className="font-semibold text-amber-700 underline"
                    onClick={() => {
                      const url = r.download_url as string
                      downloadFile(url)
                        .then(({ blob, filename }) => saveBlob(blob, filename))
                        .catch((e) => setError(errorText(e)))
                    }}
                  >
                    Download
                  </button>
                )}
              </li>
            ))}
          </ul>
        </Card>
      )}

      {job && kind && (
        <Card
          title="Before / after"
          actions={
            <div className="flex flex-wrap gap-2">
              {job.targets.map((l) => (
                <button
                  key={l}
                  type="button"
                  aria-pressed={view === l}
                  onClick={() => setView(l)}
                  className={`min-h-10 rounded-full border px-3 text-sm font-semibold ${
                    view === l ? 'border-amber-500 bg-amber-100' : 'border-slate-300 bg-white text-slate-600'
                  }`}
                >
                  <LangName code={l} />
                </button>
              ))}
            </div>
          }
        >
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="rounded-lg border border-slate-200 p-3">
              <div className="mb-2 text-xs font-bold uppercase text-slate-500">Original</div>
              <Side kind={kind} text={sourceText} lines={job.source_preview} lang={job.source === 'auto' ? 'en' : job.source} />
            </div>
            <div className="rounded-lg border border-amber-300 p-3">
              <div className="mb-2 text-xs font-bold uppercase text-slate-500">
                <LangName code={view} />
              </div>
              {viewResult?.status === 'done' ? (
                <Side kind={kind} text={results[view]} lines={viewResult.preview} lang={view} />
              ) : (
                <p className="text-sm text-slate-400">{viewResult?.status ?? 'not requested'}…</p>
              )}
            </div>
          </div>
        </Card>
      )}
    </div>
  )
}
