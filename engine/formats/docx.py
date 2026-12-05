"""Word documents (.docx, python-docx): translate paragraphs and table cells, keep the run formatting.

Every paragraph (body, tables - also nested ones - headers and footers) is one unit of text:
- If all its text has the same formatting, the whole translated paragraph goes into the first run (one run with
  that formatting; Word often splits text into many identical runs).
- If parts are formatted differently ("Your site made **412.5 kWh** this week"), each formatting group that differs
  from the paragraph's main formatting is wrapped in a temporary tag: "Your site made <f1>412.5 kWh</f1> this week".
  The pipeline protects the tags like HTML and checks they come back in order, so after translation we know which
  words get which formatting, even when the target language puts them in a different place.
- Things that are not text - tabs, line breaks, pictures, fields, hyperlinks - are kept in place as <xN/> markers
  and never sent to the model. (Hyperlink text therefore stays in the original language.)
Runs that differ only in things you cannot see (spell-check language, font hints) count as the same formatting.
Arabic: paragraphs get <w:bidi/>, runs <w:rtl/> and tables <w:bidiVisual/>, so Word lays them out right to left.
Every non-English copy gets the complex-script twins of bold/italic/size (<w:bCs/> ...), which Word uses for
Arabic and Indic scripts.
"""
from __future__ import annotations

import copy
import io
import re

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from lxml import etree

from engine import langs
from engine.formats.text import localize_texts, summarize

W_P, W_R, W_T, W_RPR, W_PPR = qn("w:p"), qn("w:r"), qn("w:t"), qn("w:rPr"), qn("w:pPr")
ITEM_TAGS = {W_R, qn("w:hyperlink"), qn("w:ins"), qn("w:smartTag"), qn("w:fldSimple"), qn("w:sdt"),
             qn("w:customXml"), qn("w:dir"), qn("w:bdo")}
DROP_IN_RUN = {qn("w:lastRenderedPageBreak")}  # Word recomputes it; it only adds a needless marker
_TOKEN = re.compile(r"(<f\d+>|</f\d+>|<x\d+/>)")

# Elements that must come AFTER the one we insert, in the order the OOXML schema requires.
_AFTER_BIDI = {qn(f"w:{t}") for t in ("adjustRightInd", "snapToGrid", "spacing", "ind", "contextualSpacing",
               "mirrorIndents", "suppressOverlap", "jc", "textDirection", "textAlignment", "textboxTightWrap",
               "outlineLvl", "divId", "cnfStyle", "rPr", "sectPr", "pPrChange")}
_AFTER_RTL = {qn(f"w:{t}") for t in ("cs", "em", "lang", "eastAsianLayout", "specVanish", "oMath", "rPrChange")}
_AFTER_BIDI_VISUAL = {qn(f"w:{t}") for t in ("tblStyleRowBandSize", "tblStyleColBandSize", "tblW", "jc",
                      "tblCellSpacing", "tblInd", "tblBorders", "shd", "tblLayout", "tblCellMar", "tblLook",
                      "tblCaption", "tblDescription", "tblPrChange")}


# Run properties that do not change how the text LOOKS. Word splits runs on them all the time (a spell-check
# language, "do not proof", a font hint on the ’ of "Today’s"), so runs are grouped while ignoring them.
_INVISIBLE = {qn("w:lang"), qn("w:noProof"), qn("w:rtl"), qn("w:cs")}
_HINT = qn("w:hint")


def _key(rpr) -> bytes:
    """What a run's formatting looks like, as bytes: equal keys = same visible formatting."""
    if rpr is None:
        return b""
    rpr = copy.deepcopy(rpr)
    for child in list(rpr):
        if child.tag in _INVISIBLE:
            rpr.remove(child)
        elif child.tag == qn("w:rFonts"):
            child.attrib.pop(_HINT, None)
            if not child.attrib:
                rpr.remove(child)
    return etree.tostring(rpr) if len(rpr) else b""


# Word draws Arabic, Devanagari, Malayalam and Tamil with the "complex script" twin of each property: a run with
# only <w:b/> shows such text NOT bold. Word itself writes both when you press Bold, so we add the missing twin.
_CS_TWINS = [(qn("w:b"), "w:bCs"), (qn("w:i"), "w:iCs"), (qn("w:sz"), "w:szCs")]


def _add_complex_script_twins(r) -> None:
    rpr = r.find(W_RPR)
    if rpr is None:
        return
    for tag, twin in _CS_TWINS:
        prop = rpr.find(tag)
        if prop is not None and rpr.find(qn(twin)) is None:
            twin_el = OxmlElement(twin)
            if prop.get(qn("w:val")) is not None:
                twin_el.set(qn("w:val"), prop.get(qn("w:val")))
            prop.addnext(twin_el)  # the schema puts each twin right after its partner


class _Para:
    """One w:p: its pieces in order - ("text", format key, text) or ("keep", rPr, element) - and how to rebuild."""

    def __init__(self, p) -> None:
        self.p = p
        self.items = [c for c in p if c.tag in ITEM_TAGS]
        self.formats: dict[bytes, object] = {}
        self.pieces: list[tuple] = []
        for item in self.items:
            if item.tag != W_R:
                self.pieces.append(("keep", None, item))
                continue
            rpr = item.find(W_RPR)
            key = _key(rpr)
            for child in item:
                if child.tag in (W_RPR, *DROP_IN_RUN):
                    continue
                if child.tag == W_T:
                    self.formats.setdefault(key, rpr)
                    if self.pieces and self.pieces[-1][0] == "text" and self.pieces[-1][1] == key:
                        self.pieces[-1] = ("text", key, self.pieces[-1][2] + (child.text or ""))
                    else:
                        self.pieces.append(("text", key, child.text or ""))
                else:
                    self.pieces.append(("keep", rpr, child))
        chars: dict[bytes, int] = {}
        for kind, key, text in self.pieces:
            if kind == "text":
                chars[key] = chars.get(key, 0) + len(text)
        self.base = max(chars, key=chars.get) if chars else b""
        self.order = list(self.formats)  # format index used in <fN> tags

    def has_text(self) -> bool:
        return any(kind == "text" and any(ch.isalpha() for ch in text) for kind, _, text in self.pieces)

    def source(self) -> str:
        """The paragraph as one string, with <fN>..</fN> for differently formatted words and <xN/> for kept items."""
        out = []
        for j, (kind, key, value) in enumerate(self.pieces):
            if kind == "keep":
                out.append(f"<x{j}/>")
            elif key == self.base:
                out.append(value)
            else:
                n = self.order.index(key)
                out.append(f"<f{n}>{value}</f{n}>")
        return "".join(out)

    def _text_run(self, key: bytes, text: str):
        r = OxmlElement("w:r")
        rpr = self.formats.get(key)
        if rpr is not None:
            r.append(copy.deepcopy(rpr))
        t = OxmlElement("w:t")
        t.text = text
        t.set(qn("xml:space"), "preserve")
        r.append(t)
        return r

    def _keep(self, j: int):
        _, rpr, element = self.pieces[j]
        if rpr is None:  # a hyperlink, field, ... : moved as it is
            return element
        r = OxmlElement("w:r")  # a tab, picture, break... from inside a run: give it its run formatting back
        r.append(copy.deepcopy(rpr))
        r.append(element)
        return r

    def rebuild(self, translated: str) -> None:
        """Replace the paragraph's runs with the translation, formatting groups and kept items in their new places."""
        new, current = [], self.base
        for part in _TOKEN.split(translated):
            if not part:
                continue
            if m := re.fullmatch(r"<f(\d+)>", part):
                current = self.order[int(m.group(1))] if int(m.group(1)) < len(self.order) else self.base
            elif re.fullmatch(r"</f\d+>", part):
                current = self.base
            elif m := re.fullmatch(r"<x(\d+)/>", part):
                j = int(m.group(1))
                if j < len(self.pieces) and self.pieces[j][0] == "keep":
                    new.append(self._keep(j))
            else:
                new.append(self._text_run(current, part))
        position = list(self.p).index(self.items[0])
        for item in self.items:
            self.p.remove(item)
        for offset, element in enumerate(new):
            self.p.insert(position + offset, element)


def _insert_in_order(parent, child, after: set) -> None:
    """Insert child before the first existing element the schema wants after it (Word rejects a wrong order)."""
    for i, existing in enumerate(parent):
        if existing.tag in after:
            parent.insert(i, child)
            return
    parent.append(child)


def _make_rtl(p) -> None:
    ppr = p.find(W_PPR)
    if ppr is None:
        ppr = OxmlElement("w:pPr")
        p.insert(0, ppr)
    if ppr.find(qn("w:bidi")) is None:
        _insert_in_order(ppr, OxmlElement("w:bidi"), _AFTER_BIDI)
    for r in p.iter(W_R):
        rpr = r.find(W_RPR)
        if rpr is None:
            rpr = OxmlElement("w:rPr")
            r.insert(0, rpr)
        if rpr.find(qn("w:rtl")) is None:
            _insert_in_order(rpr, OxmlElement("w:rtl"), _AFTER_RTL)


def _containers(doc) -> list:
    """The body plus every header/footer that has its own content (linked ones are skipped, never created)."""
    roots, seen = [doc.element.body], set()
    for section in doc.sections:
        for hf in (section.header, section.footer, section.first_page_header, section.first_page_footer,
                   section.even_page_header, section.even_page_footer):
            if not hf.is_linked_to_previous and id(hf.part) not in seen:
                seen.add(id(hf.part))
                roots.append(hf._element)
    return roots


def localize_docx(data: bytes, source: str, targets: list[str], mode: str = "full", **engine) -> dict:
    """Translate a .docx file. Returns {lang: {"docx": bytes, "segments", "summary"}}."""
    results = {}
    for tgt in targets:
        doc = Document(io.BytesIO(data))
        roots = _containers(doc)
        paragraphs = [_Para(p) for root in roots for p in root.iter(W_P)]
        units = [para for para in paragraphs if para.has_text()]
        translated = localize_texts([u.source() for u in units], source, tgt, mode, **engine) if units else []
        for unit, res in zip(units, translated):
            unit.rebuild(res["text"])
        if tgt != "en":
            for root in roots:
                for r in root.iter(W_R):
                    _add_complex_script_twins(r)
        if langs.is_rtl(tgt):
            for root in roots:
                for p in root.iter(W_P):
                    _make_rtl(p)
                for tbl_pr in root.iter(qn("w:tblPr")):
                    if tbl_pr.find(qn("w:bidiVisual")) is None:
                        _insert_in_order(tbl_pr, OxmlElement("w:bidiVisual"), _AFTER_BIDI_VISUAL)
        out = io.BytesIO()
        doc.save(out)
        segments = [s for res in translated for s in res["segments"]]
        results[tgt] = {"docx": out.getvalue(), "segments": segments, "summary": summarize(segments)}
    return results


# ---- templates (engine/templates.py): read and fill {{placeholders}} without the model -------------------------
def _own_texts(p) -> list:
    """The w:t elements of paragraph p itself (not of a paragraph nested inside it, e.g. in a text box)."""
    return [t for t in p.iter(W_T) if next(t.iterancestors(W_P), None) is p]


def paragraph_texts(data: bytes) -> list[str]:
    """The plain text of every paragraph (body, tables, headers, footers) - used to list a template's variables."""
    doc = Document(io.BytesIO(data))
    return ["".join(t.text or "" for t in _own_texts(p)) for root in _containers(doc) for p in root.iter(W_P)]


def fill_placeholders(data: bytes, pattern: re.Pattern, replace) -> bytes:
    """Replace every match of `pattern` (e.g. {{name}}) in the document's text with replace(match) -> str | None
    (None = leave it). Word often splits "{{site_name}}" over several runs; the value goes into the run where the
    placeholder starts (so it gets that run's formatting) and the rest of the placeholder is removed."""
    doc = Document(io.BytesIO(data))
    for root in _containers(doc):
        for p in root.iter(W_P):
            nodes = _own_texts(p)
            texts = [t.text or "" for t in nodes]
            spans, pos = [], 0  # (start, end) of each node in the paragraph text, before any change
            for text in texts:
                spans.append((pos, pos + len(text)))
                pos += len(text)

            def node_at(offset: int, is_end: bool) -> tuple[int, int]:
                """(node index, offset inside it) of a match's first character, or just after its last one."""
                for i, (a, b) in enumerate(spans):
                    if (a < offset <= b) if is_end else (a <= offset < b):
                        return i, offset - a
                raise ValueError("offset outside the paragraph")

            for m in reversed(list(pattern.finditer("".join(texts)))):  # right to left: earlier offsets stay valid
                value = replace(m)
                if value is None:
                    continue
                i, a = node_at(m.start(), False)
                j, b = node_at(m.end(), True)
                if i == j:
                    texts[i] = texts[i][:a] + value + texts[i][b:]
                else:
                    texts[i] = texts[i][:a] + value
                    for k in range(i + 1, j):
                        texts[k] = ""
                    texts[j] = texts[j][b:]
            for node, text in zip(nodes, texts):
                if node.text != text:
                    node.text = text
                    node.set(qn("xml:space"), "preserve")
    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()
