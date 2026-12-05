// Glossary & Memory tab.
// Glossary (data/glossary.csv): dnt = protect, never translate · rewrite = English pre-edit · replace = target
// post-edit. Every save is checked by the server first; the glossary version changes, so machine translations made
// with the old glossary are not reused.
// Translation memory: search every stored translation; editing one saves it as a HUMAN translation (PUT /api/tm),
// which always wins over the model from then on.
import { useCallback, useEffect, useState } from 'react'
import { api, errorText, LANGS, langAttrs, type GlossaryRule, type TmEntry } from '../api'
import { Button, Card, ErrorBox, LangName, Spinner } from '../components/ui'

type RuleDraft = Omit<GlossaryRule, 'id'>
const EMPTY_RULE: RuleDraft = { rule: 'dnt', source_term: '', replacement: '', languages: 'all', match: 'word', condition: '', note: '' }
const RULE_HELP = { dnt: 'never translate', rewrite: 'English pre-edit', replace: 'fix the translation' }
// "Load sample": a sentence the native review corrected in all five languages (data/seed_tm.csv).
const SAMPLE_QUERY = 'Mark as resolved'

const input = 'min-h-10 rounded-lg border border-slate-300 px-2 text-sm'

function RuleForm({ draft, onChange }: { draft: RuleDraft; onChange: (d: RuleDraft) => void }) {
  const set = (k: keyof RuleDraft, v: string) => onChange({ ...draft, [k]: v } as RuleDraft)
  return (
    <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
      <label className="flex flex-col gap-1 text-xs font-semibold">
        Rule
        <select className={input} value={draft.rule} onChange={(e) => set('rule', e.target.value)}>
          <option value="dnt">dnt · never translate</option>
          <option value="rewrite">rewrite · English pre-edit</option>
          <option value="replace">replace · fix the translation</option>
        </select>
      </label>
      <label className="flex flex-col gap-1 text-xs font-semibold">
        Term
        <input className={input} value={draft.source_term} onChange={(e) => set('source_term', e.target.value)} placeholder="plant yield" />
      </label>
      <label className="flex flex-col gap-1 text-xs font-semibold">
        Replacement
        <input
          className={input}
          value={draft.replacement}
          onChange={(e) => set('replacement', e.target.value)}
          disabled={draft.rule === 'dnt'}
          placeholder={draft.rule === 'dnt' ? '(not used)' : 'solar energy output'}
          dir="auto"
        />
      </label>
      <label className="flex flex-col gap-1 text-xs font-semibold">
        Languages
        <input className={input} value={draft.languages} onChange={(e) => set('languages', e.target.value)} placeholder="all or ml ar" />
      </label>
      <label className="flex flex-col gap-1 text-xs font-semibold">
        Match
        <select className={input} value={draft.match} onChange={(e) => set('match', e.target.value)}>
          <option value="word">word (any case)</option>
          <option value="word_cs">word_cs (exact case)</option>
          <option value="regex">regex</option>
        </select>
      </label>
      <label className="flex flex-col gap-1 text-xs font-semibold">
        Condition (English words)
        <input className={input} value={draft.condition} onChange={(e) => set('condition', e.target.value)} placeholder="inverter !transformer" />
      </label>
      <label className="flex flex-col gap-1 text-xs font-semibold sm:col-span-2">
        Note
        <input className={input} value={draft.note} onChange={(e) => set('note', e.target.value)} />
      </label>
    </div>
  )
}

function GlossaryCard() {
  const [rules, setRules] = useState<GlossaryRule[]>([])
  const [version, setVersion] = useState('')
  const [filter, setFilter] = useState('')
  const [editing, setEditing] = useState<{ id: number | null; draft: RuleDraft } | null>(null)
  const [confirmDelete, setConfirmDelete] = useState<number | null>(null)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  const apply = (r: { version: string; rules: GlossaryRule[] }) => {
    setRules(r.rules) // ids are row numbers: always take the fresh list
    setVersion(r.version)
  }

  useEffect(() => {
    api.glossary().then(apply).catch((e) => setError(errorText(e)))
  }, [])

  const save = async () => {
    if (!editing) return
    setSaving(true)
    setError('')
    try {
      apply(editing.id === null ? await api.addRule(editing.draft) : await api.updateRule(editing.id, editing.draft))
      setEditing(null)
    } catch (e) {
      setError(errorText(e))
    } finally {
      setSaving(false)
    }
  }

  const remove = async (id: number) => {
    setError('')
    try {
      apply(await api.deleteRule(id))
    } catch (e) {
      setError(errorText(e))
    } finally {
      setConfirmDelete(null)
    }
  }

  const q = filter.toLowerCase()
  const shown = rules.filter((r) => !q || [r.source_term, r.replacement, r.note, r.languages, r.rule].some((v) => v.toLowerCase().includes(q)))

  return (
    <Card
      title={
        <>
          Glossary <span className="text-sm font-normal text-slate-500">· version {version} · {rules.length} rules</span>
        </>
      }
      actions={
        <>
          <input className={input} placeholder="Filter rules…" value={filter} onChange={(e) => setFilter(e.target.value)} aria-label="Filter rules" />
          <Button onClick={() => setEditing({ id: null, draft: EMPTY_RULE })}>Add rule</Button>
        </>
      }
    >
      <ErrorBox error={error} />
      {editing && (
        <div className="mb-3 rounded-lg border border-amber-300 bg-amber-50 p-3">
          <div className="mb-2 text-sm font-bold">{editing.id === null ? 'New rule' : `Edit rule ${editing.id}`}</div>
          <RuleForm draft={editing.draft} onChange={(draft) => setEditing({ ...editing, draft })} />
          <div className="mt-2 flex gap-2">
            <Button kind="primary" onClick={save} disabled={saving || !editing.draft.source_term.trim()}>
              Save rule
            </Button>
            <Button kind="ghost" onClick={() => setEditing(null)}>
              Cancel
            </Button>
          </div>
        </div>
      )}
      <div className="max-h-[28rem] overflow-auto">
        <table className="w-full min-w-[44rem] border-collapse text-sm">
          <thead className="sticky top-0 bg-amber-50 text-left">
            <tr>
              <th className="p-2">Rule</th>
              <th className="p-2">Term</th>
              <th className="p-2">Replacement</th>
              <th className="p-2">Languages</th>
              <th className="p-2">Match / condition</th>
              <th className="p-2">Note</th>
              <th className="p-2" />
            </tr>
          </thead>
          <tbody>
            {shown.map((r) => (
              <tr key={r.id} className="border-t border-slate-200 align-top">
                <td className="p-2">
                  <span className="font-semibold">{r.rule}</span>
                  <div className="text-xs text-slate-500">{RULE_HELP[r.rule]}</div>
                </td>
                <td className="p-2 font-mono text-xs">{r.source_term}</td>
                <td className="p-2" dir="auto">
                  {r.replacement}
                </td>
                <td className="p-2">{r.languages}</td>
                <td className="p-2 text-xs">
                  {r.match}
                  {r.condition && <div className="text-slate-500">if: {r.condition}</div>}
                </td>
                <td className="p-2 text-xs text-slate-600">{r.note}</td>
                <td className="whitespace-nowrap p-2">
                  {confirmDelete === r.id ? (
                    <span className="flex gap-1">
                      <Button kind="danger" onClick={() => remove(r.id)}>
                        Delete
                      </Button>
                      <Button kind="ghost" onClick={() => setConfirmDelete(null)}>
                        Keep
                      </Button>
                    </span>
                  ) : (
                    <span className="flex gap-1">
                      <Button kind="ghost" onClick={() => setEditing({ id: r.id, draft: { ...r } })}>
                        Edit
                      </Button>
                      <Button kind="ghost" onClick={() => setConfirmDelete(r.id)}>
                        Remove
                      </Button>
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  )
}

function MemoryCard() {
  const [q, setQ] = useState('')
  const [src, setSrc] = useState('')
  const [tgt, setTgt] = useState('')
  const [entries, setEntries] = useState<TmEntry[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [editing, setEditing] = useState<{ id: number; value: string } | null>(null)
  const [note, setNote] = useState('')

  const search = useCallback(async (query: string, s: string, t: string) => {
    setLoading(true)
    setError('')
    try {
      const r = await api.searchTm(query, s, t, 200)
      setEntries(r.entries)
      setTotal(r.total)
    } catch (e) {
      setError(errorText(e))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    search('', '', '')
  }, [search])

  const save = async (e: TmEntry) => {
    if (!editing) return
    setError('')
    try {
      const r = await api.putTm(e.src, e.tgt, e.source_text, editing.value)
      setNote(`Saved as a human translation (${r.stored.map((s) => s.tier).join(', ')}).${r.notes.length ? ' ' + r.notes.join(' ') : ''}`)
      setEditing(null)
      await search(q, src, tgt)
    } catch (err) {
      setError(errorText(err))
    }
  }

  const loadSample = () => {
    setQ(SAMPLE_QUERY)
    setSrc('en')
    setTgt('')
    search(SAMPLE_QUERY, 'en', '')
  }

  const langSelect = (label: string, value: string, set: (v: string) => void) => (
    <label className="flex flex-col gap-1 text-xs font-semibold">
      {label}
      <select className={input} value={value} onChange={(e) => set(e.target.value)}>
        <option value="">any</option>
        {LANGS.map((l) => (
          <option key={l.code} value={l.code}>
            {l.native}
          </option>
        ))}
      </select>
    </label>
  )

  return (
    <Card
      title={
        <>
          Translation memory <span className="text-sm font-normal text-slate-500">· {total} entries</span>
        </>
      }
      actions={<Button onClick={loadSample}>Load sample</Button>}
    >
      <form
        className="flex flex-wrap items-end gap-2"
        onSubmit={(e) => {
          e.preventDefault()
          search(q, src, tgt)
        }}
      >
        <label className="flex min-w-[12rem] flex-1 flex-col gap-1 text-xs font-semibold">
          Search source or translation
          <input className={input} value={q} onChange={(e) => setQ(e.target.value)} placeholder="inverter" dir="auto" />
        </label>
        {langSelect('From', src, setSrc)}
        {langSelect('To', tgt, setTgt)}
        <Button kind="primary" type="submit">
          Search
        </Button>
        {loading && <Spinner />}
      </form>
      <div className="mt-2">
        <ErrorBox error={error} />
        {note && <p className="text-sm text-green-800">{note}</p>}
      </div>
      <div className="mt-2 max-h-[32rem] overflow-auto">
        <table className="w-full min-w-[40rem] border-collapse text-sm">
          <thead className="sticky top-0 bg-amber-50 text-left">
            <tr>
              <th className="p-2">Origin</th>
              <th className="p-2">Source</th>
              <th className="p-2">Translation (click to correct)</th>
            </tr>
          </thead>
          <tbody>
            {entries.map((e) => (
              <tr key={e.id} className="border-t border-slate-200 align-top">
                <td className="whitespace-nowrap p-2 text-xs">
                  <span
                    className={`rounded px-1.5 py-0.5 font-semibold ${
                      e.origin === 'human' ? 'bg-green-100 text-green-800' : 'bg-slate-100 text-slate-700'
                    }`}
                  >
                    {e.origin}
                  </span>
                  <div className="mt-1 text-slate-500">
                    {e.tier} · {e.src} → <LangName code={e.tgt} />
                  </div>
                </td>
                <td className="p-2" {...langAttrs(e.src)}>
                  {e.source_text}
                </td>
                <td className="p-2" {...langAttrs(e.tgt)}>
                  {editing?.id === e.id ? (
                    <div className="flex flex-col gap-1">
                      <textarea
                        autoFocus
                        rows={2}
                        className="w-full rounded border border-amber-500 p-1 text-base"
                        value={editing.value}
                        onChange={(ev) => setEditing({ id: e.id, value: ev.target.value })}
                        {...langAttrs(e.tgt)}
                      />
                      <div className="flex gap-1" dir="ltr">
                        <Button kind="primary" onClick={() => save(e)} disabled={!editing.value.trim()}>
                          Save as human
                        </Button>
                        <Button kind="ghost" onClick={() => setEditing(null)}>
                          Cancel
                        </Button>
                      </div>
                    </div>
                  ) : e.tier === 'exact' ? (
                    <button
                      type="button"
                      className="w-full rounded p-1 text-start text-base hover:bg-amber-50"
                      onClick={() => setEditing({ id: e.id, value: e.target_text })}
                    >
                      {e.target_text}
                    </button>
                  ) : (
                    <span className="text-base" title="Pattern entries are made from exact ones: correct the full sentence instead">
                      {e.target_text}
                    </span>
                  )}
                </td>
              </tr>
            ))}
            {!loading && entries.length === 0 && (
              <tr>
                <td colSpan={3} className="p-4 text-center text-slate-400">
                  Nothing found.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </Card>
  )
}

export default function GlossaryTab() {
  return (
    <div className="flex flex-col gap-4">
      <GlossaryCard />
      <MemoryCard />
    </div>
  )
}
