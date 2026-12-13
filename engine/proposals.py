"""Phase 1: proposal localization - one generic renderer for every starter-kit template, a store of approved
translations ("variants") and per-locale dictionaries, and exact decimal totals.

Three kinds of JSON, kept apart (the customer JSON and the English template are never modified):
  template    sample_content/proposals/templates/*.json (or imported): blocks text / conditionalText / serviceTable /
              totals, and a variables map {name: {type literal|number|date|enum, source, dictionary?}}
  variant     data/proposals/variants/<templateId>/<locale>/<sourceVersion>.json - the translated strings of ONE
              template in ONE locale for ONE version of the English source:
              {"strings": {key: {"source", "sourceHash", "text", "status": "machine"|"approved", "warnings"}}}
              key = "title", "block:<id>", "block:<id>:heading", "block:<id>:col:<colId>", "totals:<label>"
  dictionary  data/proposals/dictionaries/<locale>.json - enum labels by canonical ID, in the starter kit's shape
              {"locale", "translations": {dictionary: {id: label}}} plus "status": {"dictionary.id": seed|draft|approved}

localize(template, locale)  translates only what is missing or whose English changed (sourceHash); an "approved"
                            string (edited by a person) is never overwritten. Missing enum labels become "draft"s
                            made by the engine. All of it in ONE batched model call.
render(template, customer, locale, variant, dictionary)   never touches the model: fills {{placeholders}} with
                            values formatted by engine/locale_fmt.py (Babel, Indian digit grouping), resolves enums by
                            ID, evaluates visibleWhen, builds the service table and the totals. Bad input never
                            crashes it: a missing value shows "—", an ID with no label shows its English (or the ID
                            made readable), a non-number counts as 0 - each with a visible issue (customer_issues).
                            A new ID used by an imported customer gets an engine-drafted label at the next Localize.

Totals (starter-kit rules, Decimal, ROUND_HALF_UP to 2 places):
  line = quantity x unitPrice (rounded); subtotal = sum of included lines; discount = subtotal x discount% / 100
  (rounded); tax = (subtotal - discount) x tax% / 100 (rounded); total = subtotal - discount + tax.
  battery_inspection rows are excluded when the customer has no battery.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

from engine import locale_fmt

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / "sample_content" / "proposals"
STORE = ROOT / "data" / "proposals"
CENT = Decimal("0.01")
PLACEHOLDER = re.compile(r"\{\{\s*(\w+)\s*\}\}")
LOCALES = ("ml", "hi", "ta")
# Phase 1 translation context: proposals are solar service documents
CONTEXT = {"domain": "service"}


class ProposalError(ValueError):
    """A bad template / customer / variant (shown to the user as a 400)."""


# ---- money ------------------------------------------------------------------------------------------------------
def money(value) -> Decimal:
    """Round half-up to 2 decimals (2.675 -> 2.68), from the exact decimal of the JSON number (never a float)."""
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def number(value) -> Decimal | None:
    """The exact Decimal of a JSON number (or numeric string); None when it is missing or not a number."""
    if value is None or isinstance(value, bool):
        return None
    try:
        d = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        return None
    return d if d.is_finite() else None


def included_services(customer: dict) -> list[dict]:
    """The rows of the service table: battery_inspection is left out when the customer has no battery."""
    rows = [r for r in (customer.get("services") or []) if isinstance(r, dict)]
    if not customer.get("hasBattery"):
        rows = [r for r in rows if r.get("serviceId") != "battery_inspection"]
    return rows


def totals(customer: dict) -> dict:
    """Line totals and totals as Decimals (see the module docstring for the rules). A missing or non-numeric
    quantity, price or percentage counts as 0 (render() reports it as an issue)."""
    lines = [money((number(r.get("quantity")) or 0) * (number(r.get("unitPrice")) or 0))
             for r in included_services(customer)]
    subtotal = sum(lines, Decimal("0.00"))
    discount = money(subtotal * (number(customer.get("discountPercent")) or 0) / 100)
    tax = money((subtotal - discount) * (number(customer.get("taxPercent")) or 0) / 100)
    return {"lines": lines, "subtotal": subtotal, "discount": discount, "tax": tax,
            "total": subtotal - discount + tax}


def humanize(label_id: str) -> str:
    """English text for an ID that has no English label: 'drone_thermography' -> 'Drone thermography'."""
    text = re.sub(r"[_\-]+", " ", str(label_id)).strip()
    return text[:1].upper() + text[1:]


def customer_issues(customer: dict) -> list[dict]:
    """Data problems render() shows (never fixed silently): bad or missing numbers, zero / negative quantities,
    a currency other than rupees (shown as given, never converted)."""
    issues = []
    for i, r in enumerate(customer.get("services") or []):
        if not isinstance(r, dict):
            issues.append({"type": "bad_row", "severity": "warning", "message": f"Service row {i + 1} is not an object;"
                                                                                " it is left out."})
            continue
        sid = r.get("serviceId") or f"row {i + 1}"
        for field in ("quantity", "unitPrice"):
            n = number(r.get(field))
            if n is None:
                issues.append({"type": "bad_number", "severity": "warning",
                               "message": f"{sid}: {field} {r.get(field)!r} is not a number; counted as 0."})
            elif n < 0:
                issues.append({"type": "negative_value", "severity": "warning",
                               "message": f"{sid}: {field} is negative ({n}); check the customer file."})
        if number(r.get("quantity")) == 0:
            issues.append({"type": "zero_quantity", "severity": "info",
                           "message": f"{sid}: quantity is 0, so its line total is 0."})
    for field in ("discountPercent", "taxPercent"):
        if customer.get(field) is not None and number(customer.get(field)) is None:
            issues.append({"type": "bad_number", "severity": "warning",
                           "message": f"{field} {customer.get(field)!r} is not a number; counted as 0."})
    currency = customer.get("currency")
    if not currency:
        issues.append({"type": "missing_currency", "severity": "warning",
                       "message": "The customer file has no currency; amounts are shown in rupees (INR)."})
    elif str(currency).upper() != "INR":
        issues.append({"type": "currency_note", "severity": "info",
                       "message": f"Amounts are in {str(currency).upper()} as in the customer file (not converted)."})
    return issues


# ---- source strings and versions -------------------------------------------------------------------------------
def _h(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def source_strings(template: dict) -> dict[str, str]:
    """Every translatable English string of a template, by stable key."""
    out = {"title": template.get("title", "")}
    for b in template.get("blocks", []):
        bid = b["id"]
        if b["type"] in ("text", "conditionalText"):
            out[f"block:{bid}"] = b["sourceText"]
        elif b["type"] == "serviceTable":
            out[f"block:{bid}:heading"] = b.get("sourceText", "")
            for c in b.get("columns", []):
                out[f"block:{bid}:col:{c['id']}"] = c["sourceText"]
        elif b["type"] == "totals":
            for name, label in (b.get("labels") or {}).items():
                out[f"totals:{name}"] = label
        else:
            raise ProposalError(f"Unknown block type {b['type']!r} in block {bid!r}")
    return {k: v for k, v in out.items() if v}


def source_version(template: dict) -> str:
    """Hash of the template's English strings and structure: a new English text = a new variant version."""
    return _h(json.dumps(template, sort_keys=True, ensure_ascii=False))


# ---- storage (JSON files; a folder can be swapped for tests) ------------------------------------------------------
class ProposalStore:
    def __init__(self, root: Path = STORE, kit: Path = KIT) -> None:
        self.root, self.kit = Path(root), Path(kit)

    # templates and customers: the kit's files plus imported ones (data/proposals/templates|customers)
    def _list(self, kind: str) -> dict[str, dict]:
        out = {}
        for folder in (self.kit / kind, self.root / kind):
            for p in sorted(folder.glob("*.json")) if folder.exists() else []:
                d = json.loads(p.read_text(encoding="utf-8"))
                out[d.get("templateId") or d.get("customerId") or p.stem] = d
        return out

    def templates(self) -> dict[str, dict]:
        return self._list("templates")

    def customers(self) -> dict[str, dict]:
        return self._list("customers")

    def template(self, template_id: str) -> dict:
        t = self.templates().get(template_id)
        if t is None:
            raise KeyError(f"No template {template_id!r}")
        return t

    def customer(self, customer_id: str) -> dict:
        c = self.customers().get(customer_id)
        if c is None:
            raise KeyError(f"No customer {customer_id!r}")
        return c

    def import_json(self, kind: str, data: dict) -> str:
        """Save an imported template or customer (validated) next to the kit's; returns its id."""
        key = "templateId" if kind == "templates" else "customerId"
        if not isinstance(data, dict) or not data.get(key):
            raise ProposalError(f"A {kind[:-1]} JSON needs '{key}'")
        if kind == "templates":
            source_strings(data)  # raises on unknown block types
        safe = re.sub(r"[^\w.-]", "_", data[key])
        _write(self.root / kind / f"{safe}.json", data)
        return data[key]

    # variants
    def variant_path(self, template_id: str, locale: str, version: str) -> Path:
        return self.root / "variants" / template_id / locale / f"{version}.json"

    def variant(self, template_id: str, locale: str, version: str | None = None) -> dict | None:
        """The variant for this exact source version, else the most recently saved one (for reuse), else None."""
        folder = self.root / "variants" / template_id / locale
        if version and (folder / f"{version}.json").exists():
            return json.loads((folder / f"{version}.json").read_text(encoding="utf-8"))
        files = sorted(folder.glob("*.json"), key=lambda p: p.stat().st_mtime) if folder.exists() else []
        return json.loads(files[-1].read_text(encoding="utf-8")) if files else None

    def save_variant(self, variant: dict) -> Path:
        variant["updatedAt"] = _now()
        path = self.variant_path(variant["templateId"], variant["locale"], variant["sourceVersion"])
        _write(path, variant)
        return path

    # dictionaries
    def dictionary(self, locale: str, packs=None) -> dict:
        """The locale's enum labels: the saved file, or a new one seeded from the language pack's categories.json."""
        path = self.root / "dictionaries" / f"{locale}.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        seed: dict = {}
        if packs is not None and locale in packs.installed():
            f = packs.install_dir / locale / "categories.json"
            if f.exists():
                seed = json.loads(f.read_text(encoding="utf-8")).get("translations", {})
        status = {f"{d}.{i}": "seed" for d, labels in seed.items() for i in labels}
        return {"schemaVersion": 1, "locale": locale, "translations": seed, "status": status}

    def save_dictionary(self, dictionary: dict) -> Path:
        dictionary["updatedAt"] = _now()
        path = self.root / "dictionaries" / f"{dictionary['locale']}.json"
        _write(path, dictionary)
        return path

    def english_labels(self) -> dict:
        return json.loads((self.kit / "dictionaries" / "categories.json").read_text(encoding="utf-8"))[
            "translations"]["en"]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


# ---- localize (the only part that uses the model) -----------------------------------------------------------------
def enum_dictionaries(template: dict) -> set[str]:
    """Names of the dictionaries a template needs (enum variables + enum table columns)."""
    names = {v["dictionary"] for v in template.get("variables", {}).values() if v.get("type") == "enum"}
    for b in template.get("blocks", []):
        for c in b.get("columns", []) if b["type"] == "serviceTable" else []:
            if c.get("type") == "enum":
                names.add(c["dictionary"])
    return names


def customer_enum_ids(template: dict, customers) -> set[tuple[str, str]]:
    """(dictionary, id) pairs that customers use with this template: enum variables and enum table columns."""
    out = set()
    for c in customers:
        for v in template.get("variables", {}).values():
            if v.get("type") == "enum" and isinstance(c.get(v["source"]), str) and c.get(v["source"]):
                out.add((v["dictionary"], c[v["source"]]))
        for b in template.get("blocks", []):
            for col in b.get("columns", []) if b["type"] == "serviceTable" else []:
                if col.get("type") == "enum":
                    out |= {(col["dictionary"], r[col["id"]]) for r in c.get(b.get("repeatFrom", "services")) or []
                            if isinstance(r, dict) and isinstance(r.get(col["id"]), str) and r.get(col["id"])}
    return out


def plan_localize(template: dict, locale: str, store: ProposalStore, packs=None) -> dict:
    """What localize() would do, without the model: which strings / labels need translating."""
    version = source_version(template)
    previous = store.variant(template["templateId"], locale, version) or {"strings": {}}
    strings = source_strings(template)
    todo, kept = [], {}
    for key, src in strings.items():
        old = previous["strings"].get(key)
        if old and (old["status"] == "approved" and old.get("source") == src or old.get("sourceHash") == _h(src)):
            kept[key] = old  # same English (or a person's approved text for it): reuse, never overwrite
        else:
            todo.append(key)
    dictionary = store.dictionary(locale, packs)
    english = copy.deepcopy(store.english_labels())
    for d, i in sorted(customer_enum_ids(template, store.customers().values())):
        english.setdefault(d, {}).setdefault(i, humanize(i))  # a new ID (e.g. an imported customer's service)
    missing = [(d, i) for d in sorted(enum_dictionaries(template)) for i in english.get(d, {})
               if not dictionary["translations"].get(d, {}).get(i)]
    return {"version": version, "strings": strings, "todo": todo, "kept": kept, "dictionary": dictionary,
            "missingLabels": missing, "english": english}


def localize(template: dict, locale: str, store: ProposalStore, *, backend=None, packs=None) -> dict:
    """Translate the missing/changed strings and draft the missing enum labels (one batched model call), save the
    variant and the dictionary, and report what happened."""
    from engine import api  # the model is only needed here
    plan = plan_localize(template, locale, store, packs)
    texts = [plan["strings"][k] for k in plan["todo"]] + [plan["english"][d][i] for d, i in plan["missingLabels"]]
    result = {"items": [], "metrics": None}
    if texts:
        result = api.translate_texts(texts, "en", locale, CONTEXT, backend=backend, packs=packs)
    items = iter(result["items"])
    variant = {"schemaVersion": 1, "templateId": template["templateId"], "locale": locale,
               "sourceVersion": plan["version"], "sourceLocale": template.get("sourceLocale", "en"),
               "strings": dict(plan["kept"])}
    for key in plan["todo"]:
        item = next(items)
        src = plan["strings"][key]
        variant["strings"][key] = {"source": src, "sourceHash": _h(src), "text": item["text"], "status": "machine",
                                   "warnings": item["warnings"] + placeholder_issues(src, item["text"])}
    dictionary = plan["dictionary"]
    for d, i in plan["missingLabels"]:
        dictionary["translations"].setdefault(d, {})[i] = next(items)["text"].rstrip(".।")
        dictionary.setdefault("status", {})[f"{d}.{i}"] = "draft"
    store.save_variant(variant)
    store.save_dictionary(dictionary)
    return {"variant": variant, "dictionary": dictionary, "translated": plan["todo"], "reused": sorted(plan["kept"]),
            "draftedLabels": [f"{d}.{i}" for d, i in plan["missingLabels"]], "metrics": result["metrics"]}


def placeholder_issues(source: str, text: str) -> list[dict]:
    """Every {{placeholder}} of the English must be in the translation exactly once (any order)."""
    want, got = sorted(PLACEHOLDER.findall(source)), sorted(PLACEHOLDER.findall(text))
    if want == got:
        return []
    return [{"type": "placeholder_mismatch", "severity": "error",
             "message": f"Placeholders differ: expected {want}, found {got}. Edit the text."}]


# ---- edits ---------------------------------------------------------------------------------------------------------
def approve_string(store: ProposalStore, template: dict, locale: str, key: str, text: str) -> dict:
    """A person's edit: saved as approved (never overwritten by localize). Placeholders are checked, not fixed."""
    version = source_version(template)
    variant = store.variant(template["templateId"], locale, version)
    if not variant or variant.get("sourceVersion") != version:
        raise ProposalError("Localize this template for this language first.")
    src = source_strings(template).get(key)
    if src is None:
        raise KeyError(f"No string {key!r} in {template['templateId']}")
    variant["strings"][key] = {"source": src, "sourceHash": _h(src), "text": text, "status": "approved",
                               "warnings": placeholder_issues(src, text)}
    store.save_variant(variant)
    return variant


def approve_label(store: ProposalStore, locale: str, dictionary_name: str, label_id: str, text: str,
                  packs=None) -> dict:
    d = store.dictionary(locale, packs)
    d["translations"].setdefault(dictionary_name, {})[label_id] = text
    d.setdefault("status", {})[f"{dictionary_name}.{label_id}"] = "approved"
    store.save_dictionary(d)
    return d


def import_variant(store: ProposalStore, variant: dict) -> dict:
    for k in ("templateId", "locale", "sourceVersion", "strings"):
        if k not in variant:
            raise ProposalError(f"Not a variant file: '{k}' is missing")
    store.save_variant(variant)
    return variant


def import_dictionary(store: ProposalStore, dictionary: dict) -> dict:
    if not isinstance(dictionary.get("translations"), dict) or not dictionary.get("locale"):
        raise ProposalError("Not a dictionary file: needs 'locale' and 'translations'")
    dictionary.setdefault("status", {})
    store.save_dictionary(dictionary)
    return dictionary


# ---- render (never uses the model) --------------------------------------------------------------------------------
def format_variable(spec: dict, customer: dict, locale: str, dictionary: dict, english: dict,
                    issues: list) -> str:
    value = customer.get(spec["source"])
    kind = spec.get("type", "literal")
    if value is None or value == "":
        issues.append({"type": "missing_value", "severity": "warning",
                       "message": f"The customer has no '{spec['source']}'; shown as '—'."})
        return "—"
    if kind in ("number", "currency") and number(value) is None:
        issues.append({"type": "bad_number", "severity": "warning",
                       "message": f"'{spec['source']}' is {value!r}, not a number; shown as given."})
        return str(value)
    if kind == "literal":
        return str(value)
    if kind == "number":
        return locale_fmt.format_number(value, locale)
    if kind == "currency":
        return locale_fmt.format_money(value, locale, customer.get("currency"), always_cents=True)
    if kind == "date":
        return locale_fmt.format_date(value, locale)
    if kind == "enum":
        return label(spec["dictionary"], value, locale, dictionary, english, issues)
    raise ProposalError(f"Unknown variable type {kind!r}")


def label(dictionary_name: str, value: str, locale: str, dictionary: dict, english: dict, issues: list) -> str:
    if value is None or value == "":
        issues.append({"type": "missing_value", "severity": "warning", "message": f"No {dictionary_name} value."})
        return "—"
    text = (dictionary.get("translations", {}).get(dictionary_name) or {}).get(value)
    if text:
        return text
    known = (english.get(dictionary_name) or {}).get(value)
    issues.append({"type": "missing_label", "severity": "warning",
                   "message": f"No {locale} label for {dictionary_name}.{value}"
                              f"{'' if known else ' (a new ID, not in the English dictionary)'}; showing English. "
                              f"Localize to draft it, or add it in the dictionary."})
    return known or humanize(value)


def fill(text: str, value_of, issues: list) -> str:
    """Replace each {{name}} by value_of(name); None = not a template variable (left as is, with an issue).
    Only placeholders of VISIBLE blocks are formatted, so a hidden battery block never asks for a battery size."""
    def sub(m: re.Match) -> str:
        value = value_of(m.group(1))
        if value is None:
            issues.append({"type": "unknown_placeholder", "message": f"{{{{{m.group(1)}}}}} is not a variable."})
            return m.group(0)
        return value
    return PLACEHOLDER.sub(sub, text)


def render(template: dict, customer: dict, locale: str, variant: dict | None, dictionary: dict,
           english: dict) -> dict:
    """The proposal as structured blocks in `locale` ('en' renders the English source). No model call."""
    issues: list[dict] = []
    strings = source_strings(template)
    current = source_version(template)
    if locale == "en":
        dictionary = {"translations": english}  # English labels are the source dictionary
    else:
        if variant is None:
            raise ProposalError(f"No {locale} variant of {template['templateId']} yet: localize it first.")
        if variant.get("sourceVersion") != current:
            issues.append({"type": "stale_variant", "message": "The English template changed since this variant was "
                                                              "saved; localize again to update the changed blocks."})

    def text_of(key: str) -> str:
        if locale == "en":
            return strings[key]
        s = variant["strings"].get(key)
        if s is None:
            issues.append({"type": "missing_string", "message": f"'{key}' is not translated; showing English."})
            return strings[key]
        return s["text"]

    variables = template.get("variables", {})
    cache: dict[str, str] = {}

    def value_of(name: str) -> str | None:
        if name not in variables:
            return None
        if name not in cache:
            cache[name] = format_variable(variables[name], customer, locale, dictionary, english, issues)
        return cache[name]
    t = totals(customer)
    currency = customer.get("currency") or "INR"
    issues += customer_issues(customer)
    out_blocks = []
    for b in template.get("blocks", []):
        bid = b["id"]
        if b["type"] == "conditionalText":
            cond = b.get("visibleWhen") or {}
            if cond.get("field") not in customer:
                issues.append({"type": "condition_field_missing", "severity": "info",
                               "message": f"Block '{bid}' is shown only when '{cond.get('field')}' is "
                                          f"{cond.get('equals')!r}; the customer has no '{cond.get('field')}', "
                                          f"so it is hidden."})
            if customer.get(cond.get("field")) != cond.get("equals"):
                continue
        if b["type"] in ("text", "conditionalText"):
            out_blocks.append({"id": bid, "type": "text", "text": fill(text_of(f"block:{bid}"), value_of, issues)})
        elif b["type"] == "serviceTable":
            cols = b.get("columns", [])
            rows = []
            for r, line in zip(included_services(customer), t["lines"]):
                row = []
                for c in cols:
                    if c["id"] == "lineTotal" or c.get("calculated"):
                        row.append(locale_fmt.format_money(line, locale, currency, always_cents=True))
                    elif c.get("type") == "enum":
                        row.append(label(c["dictionary"], r.get(c["id"]), locale, dictionary, english, issues))
                    elif c.get("type") == "currency":
                        row.append(locale_fmt.format_money(number(r.get(c["id"])) or 0, locale, currency,
                                                           always_cents=True))
                    elif c.get("type") == "number":
                        row.append(locale_fmt.format_number(number(r.get(c["id"])) or 0, locale))
                    else:
                        row.append(str(r.get(c["id"], "")))
                rows.append(row)
            out_blocks.append({"id": bid, "type": "table", "heading": text_of(f"block:{bid}:heading"),
                               "columns": [text_of(f"block:{bid}:col:{c['id']}") for c in cols],
                               "numeric": [c.get("type") in ("number", "currency") or c["id"] == "lineTotal"
                                           for c in cols], "rows": rows})
        elif b["type"] == "totals":
            lines = []
            for name in (b.get("labels") or {}):
                amount = t.get(name)
                if amount is None:
                    continue
                lines.append({"key": name, "label": text_of(f"totals:{name}"),
                              "value": locale_fmt.format_money(amount, locale, currency, always_cents=True)})
            out_blocks.append({"id": bid, "type": "totals", "lines": lines})
    title = fill(text_of("title"), value_of, issues)
    unique = list({i["message"]: i for i in issues}.values())  # one line per problem, in the order found
    return {"templateId": template["templateId"], "customerId": customer.get("customerId"), "locale": locale,
            "title": title, "blocks": out_blocks, "issues": unique,
            "totals": {k: str(v) for k, v in t.items() if k != "lines"},
            "variantStatus": None if locale == "en" else _status_counts(variant)}


def _status_counts(variant: dict) -> dict:
    counts: dict[str, int] = {}
    for s in variant.get("strings", {}).values():
        counts[s["status"]] = counts.get(s["status"], 0) + 1
    return counts
