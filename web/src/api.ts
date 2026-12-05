// Typed calls to the LinguaGrid API (server/app.py; the list is in CLAUDE.md "API").
// Every URL is RELATIVE (/api/...), so the same build works on the laptop, over the phone hotspot
// (the laptop's LAN IP, port 8000) and over USB with `adb reverse` - the browser always talks to the server that
// served it. Never put a host name in an API URL.

export type Lang = 'en' | 'hi' | 'ml' | 'ta' | 'ar' | 'sw'
export type Mode = 'full' | 'no_glossary' | 'raw'

export interface LangInfo {
  code: Lang
  name: string
  native: string
  rtl: boolean
}

// The six languages (same as engine/langs.py). /api/health also sends this list as language_info.
export const LANGS: LangInfo[] = [
  { code: 'en', name: 'English', native: 'English', rtl: false },
  { code: 'hi', name: 'Hindi', native: 'हिन्दी', rtl: false },
  { code: 'ml', name: 'Malayalam', native: 'മലയാളം', rtl: false },
  { code: 'ta', name: 'Tamil', native: 'தமிழ்', rtl: false },
  { code: 'ar', name: 'Arabic', native: 'العربية', rtl: true },
  { code: 'sw', name: 'Swahili', native: 'Kiswahili', rtl: false },
]
export const TARGETS: Lang[] = ['hi', 'ml', 'ta', 'ar', 'sw']

export const langInfo = (code: string): LangInfo => LANGS.find((l) => l.code === code) ?? LANGS[0]
export const isRtl = (code: string) => langInfo(code).rtl
/** Attributes for any element that shows text in `code`: lang always, dir="rtl" for Arabic. */
export const langAttrs = (code: string) => ({ lang: code, dir: isRtl(code) ? ('rtl' as const) : ('ltr' as const) })

export interface Issue {
  type: string
  message: string
  token?: string | null
  source?: string
  key?: string
}

export interface Segment {
  source: string
  target: string
  issues: Issue[]
  from_memory: boolean
  memory_origin?: 'human' | 'machine' | null
  fallback_split: boolean
  needs_review: boolean
  protected_tokens: string[]
  rung: string
  confidence: number | null
}

export interface Summary {
  segments: number
  from_memory: number
  fallback_split: number
  needs_review: number
  issues: Issue[]
}

export interface Health {
  model_loaded: boolean
  engine: string | null
  languages: Lang[]
  language_info: LangInfo[]
  glossary_version: string
  model_calls: number | null
  model_sentences: number | null
  offline: boolean
}

export interface TranslateResult {
  source: Lang
  mode: Mode
  targets: Record<string, { text: string; segments: Segment[]; summary: Summary }>
}

export interface LocalizeJsonResult {
  bundle_name: string
  source: Lang
  targets: Record<
    string,
    {
      json: Record<string, unknown>
      translated_keys: string[]
      reused_keys: string[]
      issues: Issue[]
      summary: Summary
      segments: Record<string, Segment[]>
    }
  >
}

export interface BundleInfo {
  bundle_name: string
  lang: Lang
  src: Lang
  updated_at: string
}

export interface ChatResult {
  detected: Lang
  detection: { lang: Lang; method?: string; [k: string]: unknown } | null
  text: string
  issues: Issue[]
  segments: Segment[]
}

export interface DocResult {
  status: 'queued' | 'running' | 'done' | 'error'
  summary: Summary | null
  preview: string[] | null
  download_url: string | null
}

export interface DocJob {
  job_id: string
  filename: string
  kind: 'docx' | 'html' | 'markdown'
  source: string
  targets: Lang[]
  status: 'queued' | 'running' | 'done' | 'error'
  error: string | null
  source_preview: string[]
  results: Record<string, DocResult>
}

export type VarType = 'text' | 'number' | 'money' | 'date' | 'kwh' | 'percent'

export interface Template {
  id: number
  name: string
  kind: 'markdown' | 'html' | 'form' | 'docx'
  src: Lang
  body: string
  variables: { name: string; type: VarType }[]
  currency: string
  sample_values: Record<string, string | number>
  localized: Lang[]
  created_at: string
  updated_at: string
}

export interface RenderResult {
  lang: Lang
  locale: string
  dir: 'ltr' | 'rtl'
  kind: Template['kind']
  body: string
  missing: string[]
  body_encoding: 'text' | 'base64'
}

export interface GlossaryRule {
  id: number
  rule: 'dnt' | 'rewrite' | 'replace'
  source_term: string
  replacement: string
  languages: string
  match: 'word' | 'word_cs' | 'regex'
  condition: string
  note: string
}

export interface TmEntry {
  id: number
  tier: 'exact' | 'pattern'
  src: Lang
  tgt: Lang
  source_text: string
  target_text: string
  glossary_version: string | null
  origin: 'human' | 'machine'
  hits: number
  updated_at: string
}

/** An API error with the server's plain-English message (FastAPI's "detail"). */
export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(method: string, url: string, body?: unknown, signal?: AbortSignal): Promise<T> {
  const init: RequestInit = { method, signal }
  if (body instanceof FormData) init.body = body
  else if (body !== undefined) {
    init.body = JSON.stringify(body)
    init.headers = { 'content-type': 'application/json' }
  }
  let res: Response
  try {
    res = await fetch(url, init)
  } catch {
    throw new ApiError(0, 'Cannot reach the LinguaGrid server. Is run.bat still running?')
  }
  if (!res.ok) {
    let detail = res.statusText
    try {
      const data = await res.json()
      if (typeof data.detail === 'string') detail = data.detail
      else if (Array.isArray(data.detail)) detail = data.detail.map((d: { msg: string }) => d.msg).join('; ')
    } catch {
      /* not JSON: keep the status text */
    }
    if (res.status === 503) detail = `The translation model is not loaded. ${detail}`
    throw new ApiError(res.status, detail)
  }
  return (await res.json()) as T
}

export const api = {
  health: () => request<Health>('GET', '/api/health'),

  translate: (text: string, source: Lang | 'auto', targets: Lang[], mode: Mode, confidence = false) =>
    request<TranslateResult>('POST', '/api/translate', { text, source, targets, mode, confidence }),

  localizeJson: (data: Record<string, unknown>, targets: Lang[], bundle_name = 'field_app') =>
    request<LocalizeJsonResult>('POST', '/api/localize/json', { data, source: 'en', targets, bundle_name }),
  listBundles: () => request<BundleInfo[]>('GET', '/api/bundles'),
  getBundle: (lang: Lang, name = 'field_app') =>
    request<Record<string, unknown>>('GET', `/api/bundles/${lang}?name=${encodeURIComponent(name)}`),
  editBundle: (lang: Lang, key: string, value: string, name = 'field_app') =>
    request<{ json: Record<string, unknown>; updated_at: string }>(
      'PUT',
      `/api/bundles/${lang}?name=${encodeURIComponent(name)}`,
      { key, value },
    ),

  chat: (message: string, from: Lang | 'auto', to: Lang) =>
    request<ChatResult>('POST', '/api/chat/translate', { message, from, to }),

  uploadDocument: (file: File, targets: Lang[], source: Lang | 'auto' = 'en') => {
    const form = new FormData()
    form.append('file', file)
    form.append('targets', targets.join(','))
    form.append('source', source)
    return request<{ job_id: string }>('POST', '/api/documents', form)
  },
  documentStatus: (jobId: string) => request<DocJob>('GET', `/api/documents/${jobId}`),

  listTemplates: () => request<Template[]>('GET', '/api/templates'),
  localizeTemplate: (id: number, targets?: Lang[]) =>
    request<{ template: Template; targets: Record<string, { issues: Issue[]; summary: Summary }> }>(
      'POST',
      `/api/templates/${id}/localize`,
      targets ? { targets } : {},
    ),
  renderTemplate: (id: number, lang: Lang, values: Record<string, unknown>, arabic_digits = false) =>
    request<RenderResult>('POST', `/api/templates/${id}/render`, { lang, values, arabic_digits }),

  // Phone view (/m): the same calls with a time limit, so a dropped hotspot link fails fast instead of hanging.
  phone: {
    getBundle: (lang: Lang, signal: AbortSignal, name = 'field_app') =>
      request<Record<string, unknown>>('GET', `/api/bundles/${lang}?name=${encodeURIComponent(name)}`, undefined, signal),
    listTemplates: (signal: AbortSignal) => request<Template[]>('GET', '/api/templates', undefined, signal),
    /** Render with the template's own example values (no `values` sent); no model call on the server. */
    renderExample: (id: number, lang: Lang, signal: AbortSignal) =>
      request<RenderResult>('POST', `/api/templates/${id}/render`, { lang }, signal),
  },

  glossary: () => request<{ version: string; rules: GlossaryRule[] }>('GET', '/api/glossary'),
  addRule: (rule: Omit<GlossaryRule, 'id'>) =>
    request<{ version: string; rules: GlossaryRule[] }>('POST', '/api/glossary', rule),
  updateRule: (id: number, rule: Omit<GlossaryRule, 'id'>) =>
    request<{ version: string; rules: GlossaryRule[] }>('PUT', `/api/glossary/${id}`, rule),
  deleteRule: (id: number) => request<{ version: string; rules: GlossaryRule[] }>('DELETE', `/api/glossary/${id}`),

  searchTm: (q: string, src: string, tgt: string, limit = 200) => {
    const p = new URLSearchParams({ q, limit: String(limit) })
    if (src) p.set('src', src)
    if (tgt) p.set('tgt', tgt)
    return request<{ entries: TmEntry[]; total: number }>('GET', `/api/tm?${p}`)
  },
  putTm: (src: Lang, tgt: Lang, source_text: string, target_text: string) =>
    request<{ stored: { tier: string; source_text: string; target_text: string }[]; notes: string[] }>(
      'PUT',
      '/api/tm',
      { src, tgt, source_text, target_text },
    ),
}

/** "Something went wrong" text for the UI: never a stack trace. */
export const errorText = (e: unknown) => (e instanceof Error ? e.message : String(e))
