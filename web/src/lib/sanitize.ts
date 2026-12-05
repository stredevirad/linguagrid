// Make an HTML string safe to show inside the page (template previews, translated .html documents).
// The server already escapes template VALUES; this removes anything executable from the markup itself:
// <script>, <style>, <iframe>, <object>, <embed>, <link>, <meta>, <base>, on* event attributes, javascript: URLs
// and form actions. Everything else (tables, bold, headings, form fields, lang/dir) is kept as written.

const DROP = new Set(['SCRIPT', 'STYLE', 'IFRAME', 'OBJECT', 'EMBED', 'LINK', 'META', 'BASE', 'FRAME', 'FRAMESET'])

export function sanitizeHtml(html: string): string {
  const doc = new DOMParser().parseFromString(`<body>${html}</body>`, 'text/html')
  const walk = (el: Element) => {
    for (const child of Array.from(el.children)) {
      if (DROP.has(child.tagName)) {
        child.remove()
        continue
      }
      for (const attr of Array.from(child.attributes)) {
        const name = attr.name.toLowerCase()
        const value = attr.value.trim().toLowerCase()
        if (
          name.startsWith('on') ||
          name === 'action' ||
          name === 'formaction' ||
          name === 'srcdoc' ||
          ((name === 'href' || name === 'src' || name === 'xlink:href') && /^(javascript|vbscript|data):/.test(value))
        ) {
          child.removeAttribute(attr.name)
        }
      }
      walk(child)
    }
  }
  walk(doc.body)
  return doc.body.innerHTML
}
