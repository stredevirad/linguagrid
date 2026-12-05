// Small building blocks shared by every tab: buttons, language picker, spinner, error box, segment colouring,
// protected-token highlighting and safe document previews.
import { useEffect, useState, type ReactNode } from 'react'
import { LANGS, langAttrs, langInfo, type Lang, type Segment } from '../api'
import { markdownToHtml } from '../lib/markdown'
import { sanitizeHtml } from '../lib/sanitize'

export function Button({
  children,
  onClick,
  kind = 'secondary',
  disabled,
  type = 'button',
  title,
}: {
  children: ReactNode
  onClick?: () => void
  kind?: 'primary' | 'secondary' | 'danger' | 'ghost'
  disabled?: boolean
  type?: 'button' | 'submit'
  title?: string
}) {
  const styles = {
    primary: 'bg-solar text-slate-950 hover:bg-amber-400 border-amber-500',
    secondary: 'bg-white text-slate-800 hover:bg-slate-50 border-slate-300',
    danger: 'bg-white text-red-700 hover:bg-red-50 border-red-300',
    ghost: 'bg-transparent text-slate-600 hover:bg-slate-100 border-transparent',
  }[kind]
  return (
    <button
      type={type}
      title={title}
      onClick={onClick}
      disabled={disabled}
      className={`inline-flex min-h-10 items-center gap-2 rounded-lg border px-3 py-2 text-sm font-semibold transition disabled:cursor-not-allowed disabled:opacity-50 ${styles}`}
    >
      {children}
    </button>
  )
}

export function Spinner({ label }: { label?: string }) {
  return (
    <span className="inline-flex items-center gap-2 text-sm text-slate-600" role="status">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-amber-300 border-t-amber-600" />
      {label}
    </span>
  )
}

/** Shows how long a running job has taken so far ("Translating… 3.2 s"). */
export function Working({ label, since }: { label: string; since: number }) {
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 200)
    return () => clearInterval(t)
  }, [])
  return <Spinner label={`${label} ${((now - since) / 1000).toFixed(1)} s`} />
}

export function ErrorBox({ error }: { error: string }) {
  if (!error) return null
  return (
    <div role="alert" className="rounded-lg border border-red-300 bg-red-50 px-3 py-2 text-sm text-red-800">
      {error}
    </div>
  )
}

export function Card({ title, actions, children }: { title?: ReactNode; actions?: ReactNode; children: ReactNode }) {
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      {(title || actions) && (
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          {title && <h2 className="text-lg font-bold text-slate-900">{title}</h2>}
          {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
        </div>
      )}
      {children}
    </section>
  )
}

export function LangName({ code }: { code: string }) {
  const l = langInfo(code)
  return (
    <span>
      <span {...langAttrs(code)}>{l.native}</span>
      {code !== 'en' && <span className="ml-1 text-xs text-slate-500">({l.name})</span>}
    </span>
  )
}

/** One language from a dropdown (native names). */
export function LangSelect({
  value,
  onChange,
  withAuto,
  exclude = [],
  label,
}: {
  value: string
  onChange: (v: string) => void
  withAuto?: boolean
  exclude?: string[]
  label: string
}) {
  return (
    <label className="flex flex-col gap-1 text-sm font-semibold text-slate-700">
      {label}
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="min-h-10 rounded-lg border border-slate-300 bg-white px-2 text-base font-normal"
      >
        {withAuto && <option value="auto">Detect automatically</option>}
        {LANGS.filter((l) => !exclude.includes(l.code)).map((l) => (
          <option key={l.code} value={l.code}>
            {l.native}
            {l.code !== 'en' ? ` · ${l.name}` : ''}
          </option>
        ))}
      </select>
    </label>
  )
}

/** Several target languages as toggle chips. */
export function LangChips({
  value,
  onChange,
  options,
}: {
  value: Lang[]
  onChange: (v: Lang[]) => void
  options: Lang[]
}) {
  return (
    <div className="flex flex-wrap gap-2" role="group" aria-label="Target languages">
      {options.map((code) => {
        const on = value.includes(code)
        return (
          <button
            key={code}
            type="button"
            aria-pressed={on}
            onClick={() => onChange(on ? value.filter((c) => c !== code) : options.filter((c) => c === code || value.includes(c)))}
            className={`min-h-10 rounded-full border px-3 text-sm font-semibold ${
              on ? 'border-amber-500 bg-amber-100 text-amber-900' : 'border-slate-300 bg-white text-slate-500'
            }`}
          >
            <span {...langAttrs(code)}>{langInfo(code).native}</span>
          </button>
        )
      })}
    </div>
  )
}

/** Text with each protected token (placeholders, tags, numbers+units, brand names...) highlighted. Built as React
 *  nodes - no innerHTML - so the text can never inject markup. Longest tokens are matched first. */
export function Highlight({ text, tokens }: { text: string; tokens: string[] }) {
  const list = [...new Set(tokens.filter(Boolean))].sort((a, b) => b.length - a.length)
  if (!list.length) return <>{text}</>
  const parts: ReactNode[] = []
  let rest = text
  let key = 0
  while (rest) {
    let best = -1
    let tok = ''
    for (const t of list) {
      const i = rest.indexOf(t)
      if (i >= 0 && (best < 0 || i < best)) {
        best = i
        tok = t
      }
    }
    if (best < 0) {
      parts.push(rest)
      break
    }
    if (best > 0) parts.push(rest.slice(0, best))
    parts.push(
      <mark key={key++} className="token" title="Protected: never sent to the model as words">
        {tok}
      </mark>,
    )
    rest = rest.slice(best + tok.length)
  }
  return <>{parts}</>
}

/** Where a segment's answer came from, as a short badge. */
export function SegmentBadges({ seg }: { seg: Segment }) {
  const badges: { text: string; cls: string; title: string }[] = []
  if (seg.needs_review) badges.push({ text: 'needs review', cls: 'bg-red-100 text-red-800', title: 'A protected token could not be kept: check this sentence' })
  else if (seg.fallback_split)
    badges.push({ text: 'split fallback', cls: 'bg-amber-100 text-amber-900', title: 'Translated in pieces around a token: word order may be off' })
  if (seg.from_memory)
    badges.push(
      seg.memory_origin === 'human'
        ? { text: 'human memory', cls: 'bg-green-100 text-green-800', title: 'A person approved this translation' }
        : { text: 'memory', cls: 'bg-slate-100 text-slate-700', title: 'Reused from translation memory: no model call' },
    )
  if (seg.rung === 'memory_pattern') badges.push({ text: 'pattern', cls: 'bg-sky-100 text-sky-800', title: 'Same sentence with different numbers/names' })
  if (seg.rung === 'zz_retry') badges.push({ text: 'retried', cls: 'bg-slate-100 text-slate-700', title: 'A token was lost once; a retry kept it' })
  if (seg.confidence !== null && seg.confidence !== undefined)
    badges.push({
      text: `confidence ${Math.round(seg.confidence)}`,
      cls: seg.confidence >= 45 ? 'bg-green-50 text-green-800' : 'bg-amber-50 text-amber-900',
      title: 'Back-translation chrF score (0-100)',
    })
  return (
    <>
      {badges.map((b) => (
        <span key={b.text} title={b.title} className={`mr-1 inline-block rounded px-1.5 py-0.5 text-xs font-semibold ${b.cls}`}>
          {b.text}
        </span>
      ))}
    </>
  )
}

/** Colour for a whole segment: red = needs_review, amber = fallback_split. */
export const segmentTone = (seg: Segment) =>
  seg.needs_review ? 'border-red-400 bg-red-50' : seg.fallback_split ? 'border-amber-400 bg-amber-50' : 'border-transparent'

/** Translated segments of one language, coloured and with tokens highlighted. */
export function SegmentList({ segments, lang, showSource = false }: { segments: Segment[]; lang: string; showSource?: boolean }) {
  return (
    <div className="flex flex-col gap-1">
      {segments.map((seg, i) => (
        <div key={i} className={`rounded-md border-l-4 px-2 py-1 ${segmentTone(seg)}`}>
          {showSource && (
            <div className="text-xs text-slate-500" lang="en">
              <Highlight text={seg.source} tokens={seg.protected_tokens} />
            </div>
          )}
          <div className="text-lg leading-relaxed" {...langAttrs(lang)}>
            <Highlight text={seg.target} tokens={seg.protected_tokens} />
          </div>
          <div>
            <SegmentBadges seg={seg} />
            {seg.issues.map((iss, k) => (
              <span key={k} className="mr-1 text-xs text-red-700">
                {iss.message}
              </span>
            ))}
          </div>
        </div>
      ))}
    </div>
  )
}

/** A formatted, sanitized preview of HTML or Markdown (tables, bold, headings kept). */
export function DocPreview({ kind, body, lang }: { kind: 'html' | 'markdown' | 'form'; body: string; lang: string }) {
  const html = kind === 'markdown' ? markdownToHtml(body) : sanitizeHtml(body)
  return (
    <div
      className="doc-preview"
      {...langAttrs(lang)}
      // Template previews include a <form>: never let its button submit (it would reload the page).
      onSubmit={(e) => e.preventDefault()}
      dangerouslySetInnerHTML={{ __html: html }}
    />
  )
}

/** Save text or bytes as a file in the browser's Downloads folder. */
export function downloadBlob(data: BlobPart, filename: string, type: string) {
  const url = URL.createObjectURL(new Blob([data], { type }))
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
