import { useEffect, useState } from 'react'

// P0 placeholder: proves the Noto fonts render every script and that the API answers.
// The real six-tab UI is built in P5b.

const GREETINGS = [
  { lang: 'ml', text: 'നമസ്കാരം', font: 'Noto Sans Malayalam' },
  { lang: 'hi', text: 'नमस्ते', font: 'Noto Sans Devanagari' },
  { lang: 'ta', text: 'வணக்கம்', font: 'Noto Sans Tamil' },
  { lang: 'ar', text: 'مرحبا', font: 'Noto Sans Arabic', dir: 'rtl' as const },
  { lang: 'sw', text: 'Habari', font: 'Noto Sans' },
]

type Health = { model_loaded: boolean; languages: string[]; offline: boolean }

export default function App() {
  const [health, setHealth] = useState<Health | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    fetch('/api/health')
      .then((r) => r.json())
      .then(setHealth)
      .catch(() => setError('API not reachable'))
  }, [])

  return (
    <main className="min-h-screen bg-white text-slate-900 p-6">
      <header className="flex items-center gap-3 mb-8">
        <h1 className="text-2xl font-bold">LinguaGrid</h1>
        <span className="rounded-full bg-green-600 px-3 py-1 text-xs font-bold text-white">OFFLINE</span>
        <span className="text-sm text-slate-500">NLLB-200 600M · CTranslate2 int8</span>
      </header>

      <p className="text-4xl leading-relaxed">
        {GREETINGS.map((g, i) => (
          <span key={g.lang}>
            <span lang={g.lang} dir={g.dir} style={{ fontFamily: `"${g.font}", sans-serif` }}>
              {g.text}
            </span>
            {i < GREETINGS.length - 1 && <span className="text-solar"> · </span>}
          </span>
        ))}
      </p>

      <p className="mt-8 text-sm text-slate-600">
        API:{' '}
        {health ? (
          <span className="text-green-700">ok · languages {health.languages.join(', ')}</span>
        ) : (
          <span className="text-red-600">{error || 'checking…'}</span>
        )}
      </p>
    </main>
  )
}
