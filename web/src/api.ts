// Typed calls to the LinguaGrid API (server/app.py; the list is in CLAUDE.md "API"). In the desktop app the same
// calls go through the pywebview bridge instead of HTTP (see "Desktop bridge" below).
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
// ---- Challenge 1 (event day): Phase 2 translate, packs, model --------------------------------------------------
export type Domain = 'solar' | 'battery_management' | 'service' | 'billing' | 'general'
export const DOMAINS: { id: Domain; label: string }[] = [
  { id: 'solar', label: 'Solar / electrical' },
  { id: 'battery_management', label: 'Battery management' },
  { id: 'service', label: 'Service' },
  { id: 'billing', label: 'Billing' },
  { id: 'general', label: 'General text' },
]

export interface V2Context {
  domain?: Domain | null
  hint?: string
  protectedTerms?: string[]
}

export interface V2Warning {
  type: string
  severity: 'error' | 'warning' | 'info'
  message: string
  value?: string | null
  found?: string | null
  segment?: number
}

export interface V2Segment {
  source: string
  prepared?: string
  text: string
  warnings: V2Warning[]
  rung: string
  protected: string[]
  contextApplied?: { term: string; from: string; to: string; sense: string; origin: string }[]
}

export interface ChunkSample {
  chunks: string[]
  sourceLanguage: string
  context: V2Context | null
  intervalMs: number
  endOfInput: boolean
}

export interface ChunkResult {
  text: string
  segments: { index: number; source: string; text: string; warnings: V2Warning[]; completedByFragment: number;
    translateMs: number; readyAtMs: number }[]
  metrics: { fragments: number; segments: number; timeToFirstSegmentMs: number | null;
    simulatedFirstSegmentAtMs: number | null; intervalMs: number; cached: boolean }
}

export interface V2Metrics {
  latencyMs: number
  preprocessMs: number
  inferenceMs: number
  postprocessMs: number
  segments: number
  retries: number
  autoRepaired?: number
  repairAttempts?: number
  repairMs?: number
  modelCalls: number
  model: string | null
  cached: boolean
  coldStart?: boolean
}

export interface V2Result {
  text: string
  warnings: V2Warning[]
  segments: V2Segment[]
  separators?: string[]
  baseline: boolean
  context?: { domain: string | null; hint: string | null; protectedTerms: string[]; senses: { term: string; rewrite: string; sense: string; origin: string }[] }
  metrics: V2Metrics
}

export interface EvalSample {
  id: string
  title: string
  context: V2Context
  texts: Record<string, string>
  alternateContexts: V2Context[]
}

export interface PackInfo {
  locale: string
  name: string
  nativeName: string
  version: string
  directions: string[]
  dependencies: string[]
  installed: boolean
  active: boolean
  missingAssets: string[]
  resources: Record<string, { sizeBytes: number; sha256: string }>
  sizes: Record<string, number>
  licences: Record<string, string>
}

export interface PacksState {
  packs: PackInfo[]
  active: string[]
  assets: { id: string; name: string; repo: string; revision: string; licence: string; sizeBytes: number; installed: boolean }[]
}

export interface ModelState {
  name: string | null
  loaded: string[]
  calls: number | null
  sentences: number | null
}

// ---- Phase 1: proposals ------------------------------------------------------------------------------------------
export interface ProposalTemplate {
  templateId: string
  title: string
  sourceVersion: string
  blocks: { id: string; type: string }[]
}
export interface Customer {
  customerId: string
  customerName: string
  [k: string]: unknown
}
export interface VariantString {
  source: string
  sourceHash: string
  text: string
  status: 'machine' | 'approved'
  warnings: V2Warning[]
}
export interface Variant {
  schemaVersion: number
  templateId: string
  locale: string
  sourceVersion: string
  updatedAt?: string
  strings: Record<string, VariantString>
}
export interface ProposalDictionary {
  schemaVersion?: number
  locale: string
  translations: Record<string, Record<string, string>>
  status: Record<string, 'seed' | 'draft' | 'approved'>
}
export interface LocalizeResult {
  variant: Variant
  dictionary: ProposalDictionary
  translated: string[]
  reused: string[]
  draftedLabels: string[]
  metrics: V2Metrics | null
}
export type RenderedBlock =
  | { id: string; type: 'text'; text: string }
  | { id: string; type: 'table'; heading: string; columns: string[]; numeric: boolean[]; rows: string[][] }
  | { id: string; type: 'totals'; lines: { key: string; label: string; value: string }[] }
export interface Rendered {
  templateId: string
  customerId: string
  locale: string
  title: string
  blocks: RenderedBlock[]
  issues: { type: string; message: string; severity?: 'error' | 'warning' | 'info' }[]
  totals: Record<string, string>
  variantStatus: Record<string, number> | null
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

// ---- Desktop bridge ------------------------------------------------------------------------------------------
// In the desktop app (app_desktop.py) there is NO API server: the page is served as static files by pywebview on
// 127.0.0.1 (a random port), and every API call goes through window.pywebview.api.request(...) - a direct Python
// call into the same FastAPI app, in-process. In a browser (dev server, dev_server.bat) we use fetch as before.
interface BridgeAnswer {
  status: number
  json?: unknown
  b64?: string
  filename?: string
  mime?: string
}
interface Bridge {
  request: (method: string, path: string, body?: unknown, files?: unknown) => Promise<BridgeAnswer>
  export_phone_pack: () => Promise<{ dir: string; bundles: number; templates: number; build: string }>
}
declare global {
  interface Window {
    pywebview?: { api: Bridge }
  }
}

/** True when this page was opened by the desktop app (static server on 127.0.0.1, not a dev/test port). */
const DESKTOP_HINT =
  typeof location !== 'undefined' && location.hostname === '127.0.0.1' && !['8000', '5173', '4173'].includes(location.port)

let bridgePromise: Promise<Bridge | null> | null = null

/** The desktop bridge, or null in a normal browser. Waits for pywebview's 'pywebviewready' event in the app. */
export function getBridge(): Promise<Bridge | null> {
  if (!bridgePromise) {
    bridgePromise = new Promise((resolve) => {
      if (window.pywebview?.api) return resolve(window.pywebview.api)
      if (!DESKTOP_HINT) return resolve(null)
      const done = () => resolve(window.pywebview?.api ?? null)
      window.addEventListener('pywebviewready', done, { once: true })
      setTimeout(done, 15000) // never hang forever
    })
  }
  return bridgePromise
}

async function fileToBase64(file: Blob): Promise<string> {
  const bytes = new Uint8Array(await file.arrayBuffer())
  let binary = ''
  for (let i = 0; i < bytes.length; i += 0x8000) binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000))
  return btoa(binary)
}

function base64ToBlob(b64: string, mime: string): Blob {
  const binary = atob(b64)
  const bytes = new Uint8Array(binary.length)
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i)
  return new Blob([bytes], { type: mime })
}

/** Send one call through the bridge; FormData (uploads) becomes {field: {name, b64, type}} + plain form fields. */
async function bridgeCall(bridge: Bridge, method: string, url: string, body?: unknown): Promise<BridgeAnswer> {
  if (body instanceof FormData) {
    const fields: Record<string, string> = {}
    const files: Record<string, { name: string; b64: string; type: string }> = {}
    for (const [key, value] of body.entries()) {
      if (typeof value === 'string') fields[key] = value
      else files[key] = { name: value.name, b64: await fileToBase64(value), type: value.type }
    }
    return bridge.request(method, url, fields, files)
  }
  return bridge.request(method, url, body ?? null, null)
}

function detailOf(data: unknown, fallback: string): string {
  const d = (data as { detail?: unknown } | undefined)?.detail
  if (typeof d === 'string') return d
  if (Array.isArray(d)) return d.map((x: { msg: string }) => x.msg).join('; ')
  return fallback
}

/** A translated file (document download) as a Blob + file name, from the bridge or over HTTP. */
export async function downloadFile(url: string): Promise<{ blob: Blob; filename: string }> {
  const bridge = await getBridge()
  if (bridge) {
    const r = await bridge.request('GET', url, null, null)
    if (r.status !== 200 || r.b64 === undefined) throw new ApiError(r.status, detailOf(r.json, 'download failed'))
    return { blob: base64ToBlob(r.b64, r.mime ?? 'application/octet-stream'), filename: r.filename ?? 'download' }
  }
  const res = await fetch(url)
  if (!res.ok) throw new ApiError(res.status, res.statusText)
  const cd = res.headers.get('content-disposition') ?? ''
  return { blob: await res.blob(), filename: /filename="([^"]+)"/.exec(cd)?.[1] ?? 'download' }
}

/** Save a Blob as a file (the browser's / WebView2's normal download). */
export function saveBlob(blob: Blob, filename: string): void {
  const href = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = href
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(href), 10000)
}

async function request<T>(method: string, url: string, body?: unknown, signal?: AbortSignal): Promise<T> {
  const bridge = await getBridge()
  if (bridge) {
    const r = await bridgeCall(bridge, method, url, body)
    if (r.status < 200 || r.status >= 300) {
      let detail = detailOf(r.json, `error ${r.status}`)
      if (r.status === 503) detail = `The translation model is not loaded. ${detail}`
      throw new ApiError(r.status, detail)
    }
    return r.json as T
  }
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
    throw new ApiError(0, 'Cannot reach the LinguaGrid server. Is dev_server.bat still running?')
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

  /** Desktop app only: write the static phone pack (web/dist/phone-pack/). null in a browser. */
  exportPhonePack: async () => {
    const bridge = await getBridge()
    return bridge ? bridge.export_phone_pack() : null
  },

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

  // Challenge 1
  translateV2: (text: string, sourceLanguage: string, targetLanguage: string, context: V2Context | null, baseline = false) =>
    request<V2Result>('POST', '/api/v2/translate', { text, sourceLanguage, targetLanguage, context, baseline }),
  samples: () => request<EvalSample[]>('GET', '/api/v2/samples'),
  chunkSample: () => request<ChunkSample>('GET', '/api/v2/chunk-sample'),
  translateChunks: (req: ChunkSample & { targetLanguage: string }) =>
    request<ChunkResult>('POST', '/api/v2/translate/chunks', req),
  packs: () => request<PacksState>('GET', '/api/packs'),
  installPack: (locale: string) => request<unknown>('POST', `/api/packs/${locale}/install`),
  importPack: (path: string) => request<unknown>('POST', '/api/packs/import', { path }),
  activatePack: (locale: string, active: boolean) => request<unknown>('POST', `/api/packs/${locale}/activate`, { active }),
  removePack: (locale: string) =>
    request<{ removed: string; backup: string; assetsKept: string[]; assetsUnused: string[] }>('DELETE', `/api/packs/${locale}`),
  packFile: (locale: string, name: string) => request<Record<string, unknown>>('GET', `/api/packs/${locale}/files/${name}`),
  savePackFile: (locale: string, name: string, body: unknown) =>
    request<unknown>('PUT', `/api/packs/${locale}/files/${name}`, body),
  model: () => request<ModelState>('GET', '/api/model'),
  unloadModel: () => request<ModelState>('POST', '/api/model/unload'),

  // Phase 1
  proposalTemplates: () => request<ProposalTemplate[]>('GET', '/api/proposals/templates'),
  proposalCustomers: () => request<Customer[]>('GET', '/api/proposals/customers'),
  importProposalJson: (kind: 'templates' | 'customers', body: unknown) =>
    request<{ id: string }>('POST', `/api/proposals/import/${kind}`, body),
  localizeProposal: (templateId: string, locale: string) =>
    request<LocalizeResult>('POST', '/api/proposals/localize', { templateId, locale }),
  variant: (templateId: string, locale: string) => request<Variant>('GET', `/api/proposals/variant/${templateId}/${locale}`),
  editVariant: (templateId: string, locale: string, key: string, text: string) =>
    request<Variant>('PUT', `/api/proposals/variant/${templateId}/${locale}`, { key, text }),
  importVariant: (body: unknown) => request<Variant>('POST', '/api/proposals/variant/import', body),
  englishLabels: () => request<Record<string, Record<string, string>>>('GET', '/api/proposals/english-labels'),
  proposalDictionary: (locale: string) => request<ProposalDictionary>('GET', `/api/proposals/dictionary/${locale}`),
  editLabel: (locale: string, dictionary: string, id: string, text: string) =>
    request<ProposalDictionary>('PUT', `/api/proposals/dictionary/${locale}`, { dictionary, id, text }),
  importDictionary: (body: unknown) => request<ProposalDictionary>('POST', '/api/proposals/dictionary/import', body),
  renderProposal: (templateId: string, locale: string, customerId: string) =>
    request<Rendered>('POST', '/api/proposals/render', { templateId, locale, customerId }),
}

/** "Something went wrong" text for the UI: never a stack trace. */
export const errorText = (e: unknown) => (e instanceof Error ? e.message : String(e))
