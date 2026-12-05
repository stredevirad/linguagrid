// The field-app phone mock: one screen of the SolYield-style field app drawn from a localized i18next bundle.
// Used by the App UI strings tab (desktop preview) and the phone view at /m. Strings are HTML-escaped; only bare
// <b>/<i> come back as formatting, and {{values}} are filled with example values for a Kochi rooftop site.
import { langAttrs, type Lang } from '../api'
import { escapeHtml } from '../lib/markdown'

type Json = Record<string, unknown>

/** The string at a dotted key ("dashboard.greeting") in a nested bundle, or undefined. */
export const getPath = (data: unknown, key: string): string | undefined => {
  let node = data
  for (const part of key.split('.')) {
    if (!node || typeof node !== 'object') return undefined
    node = (node as Json)[part]
  }
  return typeof node === 'string' ? node : undefined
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

export function PhoneMock({
  bundle,
  lang,
  emptyText = 'No saved bundle for this language yet: run “Translate / sync”.',
}: {
  bundle: Json | undefined
  lang: Lang
  emptyText?: string
}) {
  const t = (key: string) => getPath(bundle, key)
  const count = Number(MOCK_VALUES.count)
  // Plural: our sample has _one / _other only. Picked here rather than by i18next, which would look for Arabic
  // _few / _many forms the bundle does not have.
  const openIssues = t(count === 1 ? 'dashboard.open_issues_one' : 'dashboard.open_issues_other')
  if (!bundle) return <p className="text-sm text-slate-500">{emptyText}</p>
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

