// Chat tab: a technician who writes English and a site owner who writes any of the six languages.
// Each message goes through POST /api/chat/translate:
//   owner      -> from "auto" (detected per message: the owner may switch language), to English;
//   technician -> from English, to the language of the owner's most recent message.
// Each pane shows the conversation in its reader's language, with the original under every translated message.
// "Replay sample" plays sample_content/chat_session.json message by message.
import { useState } from 'react'
import { api, errorText, langAttrs, type Lang, type Segment } from '../api'
import { CHAT_SESSION } from '../lib/samples'
import { Button, Card, ErrorBox, LangName, LangSelect, SegmentBadges, Working } from '../components/ui'

type Role = 'owner' | 'technician'

interface Message {
  role: Role
  original: string
  sourceLang: Lang
  targetLang: Lang
  translated: string
  detectedBy?: string
  segments: Segment[]
}

function Bubble({ msg, reader }: { msg: Message; reader: Role }) {
  const own = msg.role === reader
  // The writer sees what they wrote; the reader sees the translation with the original underneath.
  const mainText = own ? msg.original : msg.translated
  const mainLang = own ? msg.sourceLang : msg.targetLang
  const translated = !own && msg.sourceLang !== msg.targetLang
  const flagged = msg.segments.some((s) => s.needs_review)
  const split = msg.segments.some((s) => s.fallback_split)
  return (
    <div className={`flex ${own ? 'justify-end' : 'justify-start'}`}>
      <div
        className={`max-w-[85%] rounded-2xl px-3 py-2 shadow-sm ${
          own ? 'bg-amber-100' : 'bg-white ring-1 ring-slate-200'
        } ${flagged ? 'ring-2 ring-red-400' : split ? 'ring-2 ring-amber-400' : ''}`}
      >
        <div className="text-xs font-semibold text-slate-500">
          {msg.role === 'owner' ? 'Site owner' : 'Technician'}
          {msg.role === 'owner' && (
            <>
              {' '}
              · detected <LangName code={msg.sourceLang} />
            </>
          )}
        </div>
        <p className="text-lg leading-relaxed" {...langAttrs(mainLang)}>
          {mainText}
        </p>
        {translated && (
          <p className="mt-1 border-t border-slate-200 pt-1 text-sm text-slate-500" {...langAttrs(msg.sourceLang)}>
            {msg.original}
          </p>
        )}
        {translated && msg.segments.length > 0 && (
          <div className="mt-1">
            {msg.segments.map((s, i) => (
              <SegmentBadges key={i} seg={s} />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

function Composer({ label, onSend, disabled, dirLang }: { label: string; onSend: (t: string) => void; disabled: boolean; dirLang?: Lang }) {
  const [text, setText] = useState('')
  const send = () => {
    if (!text.trim()) return
    onSend(text.trim())
    setText('')
  }
  return (
    <form
      className="flex gap-2"
      onSubmit={(e) => {
        e.preventDefault()
        send()
      }}
    >
      <input
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder={label}
        aria-label={label}
        className="min-h-11 min-w-0 flex-1 rounded-lg border border-slate-300 px-3 text-base"
        {...(dirLang ? langAttrs(dirLang) : { dir: 'auto' })}
      />
      <Button kind="primary" type="submit" disabled={disabled || !text.trim()}>
        Send
      </Button>
    </form>
  )
}

export default function ChatTab() {
  const [messages, setMessages] = useState<Message[]>([])
  const [ownerLang, setOwnerLang] = useState<Lang>('ml') // until the owner writes, the technician's replies go here
  const [busy, setBusy] = useState<{ label: string; since: number } | null>(null)
  const [error, setError] = useState('')

  /** Translate one message and add it; returns the owner language to use for the next technician message. */
  const send = async (role: Role, text: string, currentOwnerLang: Lang): Promise<Lang> => {
    const from = role === 'owner' ? 'auto' : 'en'
    const to = role === 'owner' ? 'en' : currentOwnerLang
    const r = await api.chat(text, from, to)
    const sourceLang = role === 'owner' ? r.detected : 'en'
    setMessages((m) => [
      ...m,
      {
        role,
        original: text,
        sourceLang,
        targetLang: to,
        translated: r.text,
        detectedBy: r.detection?.method,
        segments: r.segments,
      },
    ])
    return role === 'owner' ? r.detected : currentOwnerLang
  }

  const sendOne = async (role: Role, text: string) => {
    setError('')
    setBusy({ label: 'Translating…', since: Date.now() })
    try {
      const lang = await send(role, text, ownerLang)
      setOwnerLang(lang)
    } catch (e) {
      setError(errorText(e))
    } finally {
      setBusy(null)
    }
  }

  const replay = async () => {
    setError('')
    setMessages([])
    const since = Date.now()
    let lang: Lang = ownerLang
    try {
      for (const [i, m] of CHAT_SESSION.messages.entries()) {
        setBusy({ label: `Replaying message ${i + 1} of ${CHAT_SESSION.messages.length}…`, since })
        lang = await send(m.role, m.text, lang)
        setOwnerLang(lang)
      }
    } catch (e) {
      setError(errorText(e))
    } finally {
      setBusy(null)
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <Card
        title="Chat"
        actions={
          <>
            <Button onClick={() => setMessages([])} disabled={!!busy || !messages.length} kind="ghost">
              Clear
            </Button>
            <Button kind="primary" onClick={replay} disabled={!!busy}>
              Load sample · replay
            </Button>
          </>
        }
      >
        <p className="text-sm text-slate-600">
          {CHAT_SESSION.title}. The site owner’s language is detected for every message (script first, then a Swahili/English
          word check), so they can switch language mid-conversation. Hinglish (Hindi in Latin letters) is not supported.
        </p>
        <div className="mt-2 flex flex-wrap items-end gap-3">
          <LangSelect label="Technician replies in" value={ownerLang} exclude={['en']} onChange={(v) => setOwnerLang(v as Lang)} />
          {busy && <Working label={busy.label} since={busy.since} />}
        </div>
      </Card>

      <ErrorBox error={error} />

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {(['technician', 'owner'] as Role[]).map((reader) => (
          <Card
            key={reader}
            title={
              reader === 'technician' ? (
                <>Technician · reads English</>
              ) : (
                <>
                  Site owner · reads <LangName code={ownerLang} />
                </>
              )
            }
          >
            <div className="flex min-h-48 flex-col gap-2 rounded-lg bg-slate-50 p-2">
              {messages.length === 0 && <p className="p-4 text-center text-sm text-slate-400">No messages yet.</p>}
              {messages.map((m, i) => (
                <Bubble key={i} msg={m} reader={reader} />
              ))}
            </div>
            <div className="mt-3">
              <Composer
                label={reader === 'technician' ? 'Reply in English…' : 'Write in any language…'}
                onSend={(t) => sendOne(reader, t)}
                disabled={!!busy}
                dirLang={reader === 'technician' ? 'en' : undefined}
              />
            </div>
          </Card>
        ))}
      </div>
    </div>
  )
}
