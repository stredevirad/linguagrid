// "Load sample" content, imported BYTE FOR BYTE from the repo's sample_content/ folder at build time
// (Vite's ?raw / ?url imports). Never paraphrase these: data/seed_tm.csv holds human translations keyed on the
// exact sentences, so a changed comma would miss the human memory.

import translateDemo from '../../../sample_content/translate_demo.txt?raw'
import fieldAppRaw from '../../../sample_content/field_app.en.json?raw'
import chatRaw from '../../../sample_content/chat_session.json?raw'
import weeklyReportMd from '../../../sample_content/weekly_report.template.md?raw'
import quoteHtml from '../../../sample_content/maintenance_quote.template.html?raw'
import serviceFormHtml from '../../../sample_content/service_request_form.html?raw'
// The Word sample is the P3 test fixture (scripts/make_docx_fixture.py); there is no .docx in sample_content/.
import sampleDocxUrl from '../../../tests/fixtures/sample_report.docx?url'

/** The demo sentences of scripts/compare_modes.py (one per line; tests/test_samples.py keeps them in step). */
export const TRANSLATE_SENTENCES: string[] = translateDemo.split(/\r?\n/).filter((l) => l.trim())

export const FIELD_APP: Record<string, unknown> = JSON.parse(fieldAppRaw)

export interface ChatSession {
  title: string
  participants: Record<string, string>
  messages: { role: 'owner' | 'technician'; text: string }[]
}
export const CHAT_SESSION: ChatSession = JSON.parse(chatRaw)

export const DOCUMENT_SAMPLES = [
  { filename: 'weekly_report.template.md', type: 'text/markdown', text: weeklyReportMd },
  { filename: 'maintenance_quote.template.html', type: 'text/html', text: quoteHtml },
  { filename: 'service_request_form.html', type: 'text/html', text: serviceFormHtml },
  { filename: 'sample_report.docx', type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', url: sampleDocxUrl },
] as const

/** A sample as a File, ready for the same upload code path as a file picked by hand. */
export async function sampleFile(sample: (typeof DOCUMENT_SAMPLES)[number]): Promise<File> {
  if ('text' in sample) return new File([sample.text], sample.filename, { type: sample.type })
  const blob = await (await fetch(sample.url)).blob()
  return new File([blob], sample.filename, { type: sample.type })
}
