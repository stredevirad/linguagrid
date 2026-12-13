# How LinguaGrid works (plain-English explainer)

## In one sentence

LinguaGrid translates solar-company text between English and Malayalam or Hindi (Tamil too) on a laptop with no
internet. It keeps the parts that must not change (numbers, signs, units, IDs, names) and picks the right meaning
of a word from the context.

## The 30-second pitch

"A free AI translator turned the meter reading '-2.5 kW' into '- 2.5 kilowatt'. The minus sign came loose and the
unit was spelled out. It also turned 'INV-03' into 'आईएनवी - 03', and it can't tell whether 'string' means a row
of solar panels or a sewing thread. LinguaGrid wraps a small open model, IndicTrans2, with three things:
- a context step that picks the right meaning;
- a protection step that hides values from the model and puts them back;
- a set of safeguards that warn you when a number, a 'not' or an 'if' goes missing.
On the starter kit's own texts, the bare model triggered 32 safeguard errors from English to Malayalam; LinguaGrid
triggered 0. It runs in ~0.1 s per sentence, on this laptop, with Wi-Fi off."

## The three tabs

1. **Proposals** (Phase 1). Choose a proposal template, a customer and a language. LinguaGrid translates the
   template's text once and drafts the missing category labels. A person can correct any paragraph or label; that
   correction is marked *approved* and is never overwritten. After that, any customer's proposal is just
   filled in: amounts come out exactly (₹1,57,394.30), dates are written the local way, and no AI is needed, even
   with the model unloaded. The translations can be exported and imported as two JSON files.
2. **Playground** (Phase 2). Paste text, pick the languages and the context (solar, battery, billing, service,
   general, or a free hint like "sewing instructions"). You see the translation with and without context, the bare
   model if you want it, the time taken, and a warning next to any sentence where something important changed.
   For each warning you can edit the sentence or keep the original text.
3. **Packs**. Each language is a small pack (~20 KB of dictionaries and a manifest). The two AI models (0.8 GB
   each) are shared by all packs. Removing Malayalam leaves Hindi working and keeps the saved proposals.

## What happens to one sentence

1. **Context.** If the domain is solar, "string" is rewritten to "PV string" *before* translation, so the model
   can't misread it. With the hint "sewing" it becomes "thread". General text is left alone.
2. **Protect.** Numbers with units ("-2.5 kW"), IDs ("INV-03"), placeholders ("{{customerName}}") and protected
   terms are swapped for markers such as `ZZ0ZZ`.
3. **Translate.** IndicTrans2 (200M parameters, int8, CPU) translates all sentences in one batch.
4. **Restore and tidy.** The markers are replaced by the original values, and the model's habits are fixed: spaces in
   "INV - 03", a lost "?", Malayalam letter forms.
5. **Check and retry.** If a marker went missing, the sentence is retried with another marker style, then in pieces.
   If it is still wrong, it is flagged for review. A value is never dropped silently.
6. **Safeguards.** The source and the translation are compared: numbers and signs, units, IDs, protected terms,
   "not", "if"/"until", import/export and charge/discharge, month names. Every difference becomes a visible warning.

## What it does not do

- It doesn't prove meaning. A fluent sentence can still shift meaning ("decrease by 20%" vs "to 20%"), and only
  the listed checks are automatic.
- The engine's own glossary and label drafts still need review by a native speaker.
- The mobile app is a plan (docs/MOBILE_INTEGRATION.md), not a build.
