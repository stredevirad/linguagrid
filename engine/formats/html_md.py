"""HTML and Markdown documents: translate the words, keep every tag, attribute and Markdown mark.

HTML (BeautifulSoup, html.parser):
- The unit of translation is a block of text with its inline markup, e.g. the inside of
  <p>Quote for <b>{{service_type}}</b> at <i>{{site_name}}</i>.</p>. The pipeline hides the tags behind [N]
  markers and checks they come back in order, so the model sees a whole sentence instead of fragments like " at ".
- Only text and the alt / title / placeholder attributes are translated. Tag names, other attributes, and anything
  inside code, pre, kbd, samp, var, script, style are never sent to the model.
- lang="xx" goes on the root (<html>, or each top-level element of a fragment); Arabic also gets dir="rtl".
- The output is re-serialised by BeautifulSoup: same tags and attributes, but void tags are written "<input .../>".

Markdown (line by line, no Markdown library needed):
- Code fences and table separator rows (|---|) are copied unchanged.
- Line prefixes (#, >, -, *, +, 1., task boxes) and table pipes are kept; each table cell is translated alone.
- Inline marks become temporary tags (**x** -> <md-b>x</md-b>) so the pipeline protects them like HTML; inline code
  and link targets are kept verbatim. Trailing double spaces (hard line breaks) are kept.
"""
from __future__ import annotations

import re

from bs4 import BeautifulSoup, Comment, NavigableString, Tag

from engine import langs
from engine.formats.text import localize_texts, summarize

# ---- HTML ------------------------------------------------------------------------------------------------------
SKIP = {"script", "style", "pre", "code", "kbd", "samp", "var", "template", "svg", "math", "noscript"}
KEEP_INLINE = {"code", "kbd", "samp", "var"}  # inline, but their text is not language (commands, values)
INLINE = {"a", "abbr", "b", "bdi", "bdo", "br", "cite", "data", "del", "dfn", "em", "font", "i", "img", "ins", "mark",
          "q", "s", "small", "span", "strong", "sub", "sup", "time", "u", "wbr"} | KEEP_INLINE
TEXT_ATTRS = ("alt", "title", "placeholder")
_KEEP_TAG = "lg-keep"
_ATTR_MARK = "lg-attr-"


def _has_letters(text: str) -> bool:
    return any(ch.isalpha() for ch in text)


def _is_text(node) -> bool:
    return type(node) is NavigableString  # not a Comment, CData, Doctype...


def _inline_only(el: Tag) -> bool:
    """True if el holds only text and inline elements (so its inside reads as running text)."""
    for child in el.children:
        if isinstance(child, Tag):
            if child.name not in INLINE or (child.name not in KEEP_INLINE and not _inline_only(child)):
                return False
    return True


def _inside_skip(el) -> bool:
    return any(p.name in SKIP for p in el.parents if isinstance(p, Tag))


class _Unit:
    """One piece of the document to translate: an element's inside (with its inline tags) or a lone text node."""

    def __init__(self, node, is_element: bool) -> None:
        self.node, self.is_element = node, is_element
        self.keeps: list[Tag] = []

    def text(self) -> str:
        if not self.is_element:
            return str(self.node)
        for kept in self.node.find_all(KEEP_INLINE):  # <code>reboot.sh</code> is kept verbatim
            if not any(p is k for k in self.keeps for p in kept.parents):
                self.keeps.append(kept)
        for i, kept in enumerate(self.keeps):
            kept.replace_with(BeautifulSoup(f'<{_KEEP_TAG} n="{i}"></{_KEEP_TAG}>', "html.parser").contents[0])
        return self.node.decode_contents(formatter=None)

    def put(self, translated: str) -> None:
        if not self.is_element:
            self.node.replace_with(NavigableString(translated))
            return
        fragment = BeautifulSoup(translated, "html.parser")
        self.node.clear()
        for child in list(fragment.contents):
            self.node.append(child.extract())
        for marker in self.node.find_all(_KEEP_TAG):
            marker.replace_with(self.keeps[int(marker.get("n", 0))])


def _hide_attributes(root) -> list[str]:
    """Replace every alt/title/placeholder value by "lg-attr-N" and return the original values.

    The values are translated in the same batch as the text. Hiding them first matters for an <img alt> inside
    a translated paragraph: the paragraph is rebuilt from its tags, and the placeholder rides along unchanged."""
    values: list[str] = []
    for tag in root.find_all(True):
        if tag.name in SKIP or _inside_skip(tag):
            continue
        for attr in TEXT_ATTRS:
            if tag.has_attr(attr) and _has_letters(tag[attr]):
                values.append(tag[attr])
                tag[attr] = f"{_ATTR_MARK}{len(values) - 1}"
    return values


def _show_attributes(root, translated: list[str]) -> None:
    for tag in root.find_all(True):
        for attr in TEXT_ATTRS:
            m = re.fullmatch(rf"{_ATTR_MARK}(\d+)", tag.get(attr) or "")
            if m:
                tag[attr] = translated[int(m.group(1))]


def _collect(root) -> list[_Unit]:
    """Find every text unit, in document order (the same order every time for the same input)."""
    units: list[_Unit] = []

    def walk(el) -> None:
        for child in list(el.children):
            if isinstance(child, Tag):
                if child.name in SKIP:
                    continue
                if _has_letters(child.get_text()) and _inline_only(child):
                    units.append(_Unit(child, is_element=True))
                else:
                    walk(child)
            elif _is_text(child) and _has_letters(child):
                units.append(_Unit(child, is_element=False))  # loose text next to block elements

    walk(root)
    return units


def _mark_language(soup: BeautifulSoup, lang: str) -> None:
    roots = [soup.html] if soup.html else [c for c in soup.contents if isinstance(c, Tag)]
    for root in roots:
        root["lang"] = lang
        if langs.is_rtl(lang):
            root["dir"] = "rtl"


def localize_html(html: str, source: str, targets: list[str], mode: str = "full", **engine) -> dict:
    """Translate an HTML document or fragment. Returns {lang: {"html", "segments", "summary"}}."""
    results = {}
    for tgt in targets:
        soup = BeautifulSoup(html, "html.parser")
        attr_values = _hide_attributes(soup)
        units = _collect(soup)
        texts = [u.text() for u in units] + attr_values
        translated = localize_texts(texts, source, tgt, mode, **engine) if texts else []
        for unit, res in zip(units, translated):
            unit.put(res["text"])
        _show_attributes(soup, [res["text"] for res in translated[len(units):]])
        _mark_language(soup, tgt)
        segments = [s for res in translated for s in res["segments"]]
        results[tgt] = {"html": str(soup), "segments": segments, "summary": summarize(segments)}
    return results


# ---- Markdown --------------------------------------------------------------------------------------------------
_FENCE = re.compile(r"^\s*(```|~~~)")
_TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
_PREFIX = re.compile(r"^\s*(?:(?:#{1,6}|>|[-*+]|\d+[.)])[ \t]+(?:\[[ xX]\][ \t]+)?)*")
_CELL_SPLIT = re.compile(r"(?<!\\)\|")

_INLINE_CODE = re.compile(r"(`+)(.+?)\1")
_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_LINK = re.compile(r"\[([^\]]+)\]\(([^)]*)\)")
_EMPHASIS = [  # (pattern, tag); bold before italic
    (re.compile(r"\*\*(?=\S)(.+?)(?<=\S)\*\*"), "md-b"),
    (re.compile(r"(?<![_\w])__(?=\S)(.+?)(?<=\S)__(?![_\w])"), "md-bu"),
    (re.compile(r"(?<![*\w])\*(?=\S)(.+?)(?<=\S)\*(?![*\w])"), "md-i"),
    (re.compile(r"(?<![_\w])_(?=\S)(.+?)(?<=\S)_(?![_\w])"), "md-iu"),
    (re.compile(r"~~(?=\S)(.+?)(?<=\S)~~"), "md-s"),
]
_MARKS = {"md-b": "**", "md-bu": "__", "md-i": "*", "md-iu": "_", "md-s": "~~"}


def md_to_tags(text: str) -> tuple[str, list[str]]:
    """'Clean **now**, run `x`' -> ('Clean <md-b>now</md-b>, run <md-k0/>', ['`x`']). Link targets go in the
    keep list too: [text](url) -> <md-a1>text</md-a1>."""
    keeps: list[str] = []

    def keep(m: re.Match) -> str:
        keeps.append(m.group(0))
        return f"<md-k{len(keeps) - 1}/>"

    def link(m: re.Match) -> str:
        keeps.append(m.group(2))
        n = len(keeps) - 1
        return f"<md-a{n}>{m.group(1)}</md-a{n}>"

    text = _INLINE_CODE.sub(keep, text)
    text = _IMAGE.sub(keep, text)
    text = _LINK.sub(link, text)
    for pattern, tag in _EMPHASIS:
        text = pattern.sub(lambda m, t=tag: f"<{t}>{m.group(1)}</{t}>", text)
    return text, keeps


def tags_to_md(text: str, keeps: list[str]) -> str:
    """Undo md_to_tags on the translation. Spaces the model put just inside a mark are removed ("** x**" would not
    be bold in Markdown)."""
    for tag, mark in _MARKS.items():
        text = re.sub(rf"<{tag}>\s*", mark, text)
        text = re.sub(rf"\s*</{tag}>", mark, text)
    text = re.sub(r"<md-a(\d+)>\s*(.*?)\s*</md-a\1>", lambda m: f"[{m.group(2)}]({keeps[int(m.group(1))]})", text)
    return re.sub(r"<md-k(\d+)/>", lambda m: keeps[int(m.group(1))], text)


def _md_units(markdown: str) -> list[tuple[int, int, int]]:
    """(line index, start, end) of every translatable span: a line's text after its prefix, or a table cell."""
    units, in_fence = [], False
    for n, line in enumerate(markdown.split("\n")):
        if _FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence or _TABLE_SEP.match(line) or not _has_letters(line):
            continue
        if line.lstrip().startswith("|"):
            pos = 0
            for cell in _CELL_SPLIT.split(line):
                if _has_letters(cell):
                    units.append((n, pos, pos + len(cell)))
                pos += len(cell) + 1
        else:
            units.append((n, _PREFIX.match(line).end(), len(line)))
    return units


def localize_markdown(markdown: str, source: str, targets: list[str], mode: str = "full", **engine) -> dict:
    """Translate Markdown. Returns {lang: {"markdown", "segments", "summary"}}."""
    units = _md_units(markdown)
    lines = markdown.split("\n")
    converted = [md_to_tags(lines[n][a:b]) for n, a, b in units]
    results = {}
    for tgt in targets:
        translated = localize_texts([t for t, _ in converted], source, tgt, mode, **engine) if units else []
        out = list(lines)
        for (n, a, b), (_, keeps), res in reversed(list(zip(units, converted, translated))):  # right to left
            out[n] = out[n][:a] + tags_to_md(res["text"], keeps) + out[n][b:]
        segments = [s for res in translated for s in res["segments"]]
        results[tgt] = {"markdown": "\n".join(out), "segments": segments, "summary": summarize(segments)}
    return results
