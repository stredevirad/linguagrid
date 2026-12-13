// Language packs (engine/packs.py): install / activate / remove per locale, the shared model assets, the model in
// memory (unload button), and an editor for each pack's dictionaries (domains.json = Phase 2 context senses and
// safeguard cues; glossary.json + categories.json = the starter kit's dictionaries). Nothing here downloads anything:
// packs are imported from a local folder or .zip, models from scripts/setup_models.py.
import { useEffect, useState } from 'react'
import { api, errorText, type ModelState, type PacksState } from '../api'
import { Button, Card, ErrorBox } from '../components/ui'

const mb = (n?: number) => (!n ? '–' : n < 1e6 ? `${Math.max(1, Math.round(n / 1e3))} KB` : `${(n / 1e6).toFixed(n > 1e8 ? 0 : 1)} MB`)

function Editor({ locales }: { locales: string[] }) {
  const [locale, setLocale] = useState(locales[0] ?? '')
  const [file, setFile] = useState('domains.json')
  const [body, setBody] = useState('')
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')
  useEffect(() => {
    if (!locales.includes(locale)) setLocale(locales[0] ?? '')
  }, [locales.join(',')]) // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!locale) return
    setErr('')
    setMsg('')
    api
      .packFile(locale, file)
      .then((j) => setBody(JSON.stringify(j, null, 2)))
      .catch((e) => setErr(errorText(e)))
  }, [locale, file])
  async function save() {
    setErr('')
    setMsg('')
    let parsed: unknown
    try {
      parsed = JSON.parse(body)
    } catch (e) {
      setErr(`Not valid JSON: ${errorText(e)}`)
      return
    }
    try {
      await api.savePackFile(locale, file, parsed)
      setMsg(
        `Saved ${locale}/${file}. ` +
          (file === 'domains.json'
            ? 'The next translation uses the new sense rules and safeguard cues.'
            : file === 'categories.json'
              ? 'New proposal dictionaries start from these labels (saved dictionaries are never overwritten).'
              : 'preserveExact terms are kept unchanged; the next translation checks the preferred terms.'),
      )
    } catch (e) {
      setErr(errorText(e))
    }
  }
  if (!locales.length) return null
  return (
    <Card title="Edit a pack's dictionaries">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <select className="rounded border border-slate-300 p-2" value={locale} onChange={(e) => setLocale(e.target.value)}>
          {locales.map((l) => (
            <option key={l}>{l}</option>
          ))}
        </select>
        <select className="rounded border border-slate-300 p-2" value={file} onChange={(e) => setFile(e.target.value)}>
          <option value="domains.json">domains.json (context senses, safeguard cues)</option>
          <option value="glossary.json">glossary.json (terms)</option>
          <option value="categories.json">categories.json (service labels)</option>
        </select>
        <Button kind="primary" onClick={save}>
          Save
        </Button>
        {msg ? <span className="text-green-700">{msg}</span> : null}
      </div>
      {err ? <ErrorBox error={err} /> : null}
      <textarea
        lang={locale}
        spellCheck={false}
        className="mt-2 h-96 w-full rounded border border-slate-300 p-2 font-mono text-sm"
        value={body}
        onChange={(e) => setBody(e.target.value)}
      />
    </Card>
  )
}

export default function PacksTab() {
  const [state, setState] = useState<PacksState | null>(null)
  const [model, setModel] = useState<ModelState | null>(null)
  const [err, setErr] = useState('')
  const [note, setNote] = useState('')
  const [confirm, setConfirm] = useState('')
  const [importPath, setImportPath] = useState('')

  const refresh = () => {
    api.packs().then(setState).catch((e) => setErr(errorText(e)))
    api.model().then(setModel).catch(() => setModel(null))
  }
  useEffect(refresh, [])

  async function act(f: () => Promise<unknown>, done: string) {
    setErr('')
    setNote('')
    try {
      const r = await f()
      setNote(done + (r && typeof r === 'object' && 'backup' in r ? ` Backup: ${(r as { backup: string }).backup}` : ''))
    } catch (e) {
      setErr(errorText(e))
    }
    setConfirm('')
    refresh()
  }

  const installed = state?.packs.filter((p) => p.installed).map((p) => p.locale) ?? []
  return (
    <div className="space-y-4">
      <Card title="Language packs">
        <p className="mb-2 text-sm text-slate-600">
          Each pack = one regional language, both directions with English. Packs share two model assets (installed once).
          Removing a pack keeps saved proposal variants, dictionaries and the shared models.
        </p>
        {err ? <ErrorBox error={err} /> : null}
        {note ? <p className="mb-2 rounded bg-green-50 p-2 text-sm text-green-800">{note}</p> : null}
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b text-left text-slate-500">
              <th className="py-1">Pack</th>
              <th>Directions</th>
              <th>Version</th>
              <th>Pack files</th>
              <th>Status</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {state?.packs.map((p) => (
              <tr key={p.locale} className="border-b border-slate-100" data-testid={`pack-${p.locale}`}>
                <td className="py-2">
                  <b>{p.name}</b> <span lang={p.locale}>{p.nativeName}</span> <code className="text-xs">{p.locale}</code>
                </td>
                <td>{p.directions.join(', ')}</td>
                <td>{p.version}</td>
                <td title={Object.entries(p.licences).map(([k, v]) => `${k}: ${v}`).join('\n')}>
                  {mb(Object.values(p.resources).reduce((a, r) => a + r.sizeBytes, 0) || undefined)}
                </td>
                <td>
                  {!p.installed ? (
                    <span className="font-semibold text-slate-600">not installed · ready to install</span>
                  ) : p.missingAssets.length ? (
                    <span className="text-red-700">needs {p.missingAssets.join(', ')}</span>
                  ) : p.active ? (
                    <span className="font-semibold text-green-700">active</span>
                  ) : (
                    <span className="text-amber-700">inactive</span>
                  )}
                </td>
                <td className="space-x-1 text-right">
                  {!p.installed ? (
                    <Button onClick={() => act(() => api.installPack(p.locale), `Installed ${p.locale}.`)}>Install</Button>
                  ) : (
                    <>
                      <Button
                        onClick={() =>
                          act(() => api.activatePack(p.locale, !p.active), `${p.locale} ${p.active ? 'deactivated' : 'activated'}.`)
                        }
                      >
                        {p.active ? 'Deactivate' : 'Activate'}
                      </Button>
                      {confirm === p.locale ? (
                        <Button kind="danger" onClick={() => act(() => api.removePack(p.locale), `Removed ${p.locale}.`)}>
                          Confirm remove
                        </Button>
                      ) : (
                        <Button kind="danger" onClick={() => setConfirm(p.locale)}>
                          Remove
                        </Button>
                      )}
                    </>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="mt-3 flex flex-wrap items-center gap-2 text-sm">
          <input
            className="min-w-72 flex-1 rounded border border-slate-300 p-2"
            placeholder="Import a pack from a local folder or .zip (full path)"
            value={importPath}
            onChange={(e) => setImportPath(e.target.value)}
          />
          <Button disabled={!importPath.trim()} onClick={() => act(() => api.importPack(importPath.trim()), 'Pack imported.')}>
            Import
          </Button>
        </div>
      </Card>

      <Card title="Shared model assets">
        <table className="w-full text-sm">
          <tbody>
            {state?.assets.map((a) => (
              <tr key={a.id} className="border-b border-slate-100">
                <td className="py-1">
                  <b>{a.id}</b> · {a.name}
                </td>
                <td className="text-xs text-slate-500">
                  {a.repo}@{a.revision.slice(0, 7)} · {a.licence}
                </td>
                <td>{mb(a.sizeBytes)}</td>
                <td>{a.installed ? <span className="text-green-700">installed</span> : <span className="text-red-700">missing</span>}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="mt-3 flex flex-wrap items-center gap-3 text-sm">
          <span>
            In memory: <b>{model?.loaded.length ? model.loaded.join(', ') : 'nothing (loads on first use)'}</b> · model calls{' '}
            {model?.calls ?? '–'}
          </span>
          <Button kind="danger" onClick={() => act(() => api.unloadModel(), 'Models unloaded from memory.')}>
            Unload model
          </Button>
        </div>
      </Card>

      <Editor locales={installed} />
    </div>
  )
}
