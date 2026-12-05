// A small, safe Markdown -> HTML renderer for previews (weekly report template, translated .md documents).
// Covers what our content uses: # headings, paragraphs, "two spaces" line breaks, **bold**, *italic* / _italic_,
// ~~strike~~, `code`, - / 1. lists, > quotes, | tables |, --- rules and ``` fences.
// SAFETY: every piece of text is HTML-escaped FIRST, so a value such as "<script>" or "A & B" typed into a
// template field shows up as text, never as markup. Links are not turned into <a> (previews need no links).

export function escapeHtml(s: string): string {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;')
}

/** Inline formatting on ONE line of already-escaped text. */
function inline(escaped: string): string {
  const codes: string[] = []
  let s = escaped.replace(/`([^`]+)`/g, (_, c: string) => {
    codes.push(`<code>${c}</code>`)
    return `\u0000${codes.length - 1}\u0000`
  })
  s = s
    // A filled-in value that the server isolated with FSI (U+2068) ... PDI (U+2069) (right-to-left templates)
    // becomes a <bdi> element, so the CSS in index.css can keep it together on one line.
    .replace(/\u2068([^\u2068\u2069]*)\u2069/g, '<bdi>$1</bdi>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/__(.+?)__/g, '<strong>$1</strong>')
    .replace(/~~(.+?)~~/g, '<del>$1</del>')
    .replace(/(^|[^*\w])\*(?!\s)(.+?)\*(?!\w)/g, '$1<em>$2</em>')
    .replace(/(^|[^_\w])_(?!\s)(.+?)_(?!\w)/g, '$1<em>$2</em>')
  return s.replace(/\u0000(\d+)\u0000/g, (_, i: string) => codes[Number(i)])
}

const isTableRow = (line: string) => /^\s*\|.*\|\s*$/.test(line)
const isSeparatorRow = (line: string) => /^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$/.test(line)
const cells = (line: string) =>
  line
    .trim()
    .replace(/^\|/, '')
    .replace(/\|$/, '')
    .split('|')
    .map((c) => c.trim())

export function markdownToHtml(md: string): string {
  const lines = md.replace(/\r\n?/g, '\n').split('\n')
  const out: string[] = []
  let para: string[] = []

  const flushPara = () => {
    if (!para.length) return
    // A line ending in two spaces is a hard line break; other line ends are just spaces.
    const html = para
      .map((l, i) => inline(escapeHtml(l.replace(/\s+$/, ''))) + (i < para.length - 1 ? (/ {2,}$/.test(l) ? '<br>' : ' ') : ''))
      .join('')
    out.push(`<p>${html}</p>`)
    para = []
  }

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i]
    if (/^\s*```/.test(line)) {
      flushPara()
      const code: string[] = []
      for (i++; i < lines.length && !/^\s*```/.test(lines[i]); i++) code.push(lines[i])
      out.push(`<pre><code>${escapeHtml(code.join('\n'))}</code></pre>`)
      continue
    }
    if (!line.trim()) {
      flushPara()
      continue
    }
    const heading = /^(#{1,6})\s+(.*)$/.exec(line)
    if (heading) {
      flushPara()
      const n = heading[1].length
      out.push(`<h${n}>${inline(escapeHtml(heading[2].trim()))}</h${n}>`)
      continue
    }
    if (/^\s*(-{3,}|\*{3,})\s*$/.test(line)) {
      flushPara()
      out.push('<hr>')
      continue
    }
    if (isTableRow(line) && i + 1 < lines.length && isSeparatorRow(lines[i + 1])) {
      flushPara()
      const head = cells(line).map((c) => `<th>${inline(escapeHtml(c))}</th>`).join('')
      const body: string[] = []
      for (i += 2; i < lines.length && isTableRow(lines[i]); i++) {
        body.push(`<tr>${cells(lines[i]).map((c) => `<td>${inline(escapeHtml(c))}</td>`).join('')}</tr>`)
      }
      i--
      out.push(`<table><thead><tr>${head}</tr></thead><tbody>${body.join('')}</tbody></table>`)
      continue
    }
    const list = /^\s*([-*+]|\d+[.)])\s+(.*)$/.exec(line)
    if (list) {
      flushPara()
      const ordered = /\d/.test(list[1])
      const items: string[] = []
      for (; i < lines.length; i++) {
        const m = /^\s*([-*+]|\d+[.)])\s+(.*)$/.exec(lines[i])
        if (!m || /\d/.test(m[1]) !== ordered) break
        items.push(`<li>${inline(escapeHtml(m[2]))}</li>`)
      }
      i--
      out.push(ordered ? `<ol>${items.join('')}</ol>` : `<ul>${items.join('')}</ul>`)
      continue
    }
    const quote = /^\s*>\s?(.*)$/.exec(line)
    if (quote) {
      flushPara()
      out.push(`<blockquote>${inline(escapeHtml(quote[1]))}</blockquote>`)
      continue
    }
    para.push(line)
  }
  flushPara()
  return out.join('\n')
}
