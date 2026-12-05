# How LinguaGrid works (explainer for the judges)

## In one sentence

LinguaGrid takes the text a solar company sends to its customers (app screens, chat messages, reports, quotes,
forms) and turns it into Hindi, Malayalam, Tamil, Arabic or Swahili on a laptop with no internet. It does this
without breaking the parts a computer needs, like names in curly brackets, numbers, units and formatting.
English is the sixth language. Chat messages and typed text can also go from any of the five back into English.

## The 60-second pitch (say this out loud)

"SolYield works in 15 countries. A homeowner in Kochi, an installer in Chennai and a site manager in Nairobi should
each see the app, the chat and the weekly report in their own language. Free AI translators exist, but when I tested
one on SolYield-style text it broke `{{customer}}` in all five languages. In Hindi it became a Hindi word, and in
Malayalam, Tamil and Arabic it just disappeared, so the app would print nonsense. It also translated 'plant yield' as
a crop harvest. LinguaGrid wraps the AI model with a safety layer. It hides the parts that must not change, fixes
solar vocabulary, checks every answer and remembers corrections. Reports become reusable templates: translate once,
then fill in each site's numbers every week. It all runs on this laptop with Wi-Fi off. The phone connects to it with
a USB cable or over the phone's hotspot, and it keeps working after I unplug it."

## What it can do

1. **Translate app screens.** Give it the app's list of on-screen texts (the same JSON file a React Native app uses)
   and get the same list back in five languages. When one English text changes, only that text is translated again.
   A person can correct any cell, and the correction is kept. Arabic is shown right-to-left in a phone preview.
2. **Run a two-language chat.** A technician types in English and a site owner replies in Malayalam, Hindi or
   Swahili. Each side reads their own language, with the original shown underneath. LinguaGrid works out which
   language each message is in. Hindi, Malayalam, Tamil and Arabic each have their own alphabet, so the letters
   alone tell them apart. To separate English from Swahili it looks for common Swahili words, with a small
   language-ID model as a tie-breaker.
3. **Translate documents and web pages.** It works on Word (.docx), HTML and Markdown files and keeps bold text,
   tables, headings, links and tags in place. Arabic files are marked right-to-left.
4. **Reusable templates.** The weekly solar health report, a maintenance quote and a service request form are each
   translated once and saved. After that, filling one in for a site takes under 0.1 seconds for all six
   languages and never touches the AI model. Numbers are written the local way: ₹1,25,000 in India, Arabic dates in
   Arabic, and Arabic-Indic digits (٠-٩) if you want them.
5. **A solar glossary.** It has 43 editable rules:
   - 21 rules keep brand names (SolYield, Sungrow, SMA…), units (kWh, kWp) and IDs (INV-02, E-21) untouched.
   - 20 rules rewrite confusing English before translation, such as "soiling" and "plant yield".
   - 2 rules fix a word after translation. One turns Arabic "transformer" into "inverter", but only when the English
     said "inverter".

   Most rewrites and both fixes come from a mistake we measured, or from a native speaker's review. The rest
   cover other wordings of the same terms ("energy yield", "power generation").
6. **A memory.** When a person corrects a translation, LinguaGrid uses the corrected version every time after that.
   It even reuses it when only the numbers change: a correction of "Generated 412.5 kWh today" also covers
   "Generated 518.2 kWh today". Human corrections always beat machine answers.
7. **A phone page that works without the laptop.** Open `/m` on the phone. It saves every translated app screen and
   report on the phone. Then unplug the cable: the page still reloads, switches languages (including Arabic
   right-to-left) and shows the saved reports.

## How it works, in plain words

Think of the AI model as a very fast translator who has never worked in solar and doesn't know which words are code.
LinguaGrid is the editor standing next to them. For every sentence:

1. **Check the memory.** Have we translated this exact sentence before, or has a human corrected it? Then reuse
   that answer. It's faster and always consistent.
2. **Fix the jargon.** Swap words the model misunderstands for plainer English first. "Soiling" becomes "dust on
   the panels", "plant yield" becomes "solar site energy output", and "AMC" becomes "annual maintenance contract".
3. **Hide what must not change.** Replace things like `{{customer}}`, `412.5 kWh`, `₹1,250`, `<b>`, web addresses
   and brand names with numbered stickers (`[0]`, `[1]`…), so the translator can't touch them. If we have already
   translated the same sentence with only the hidden numbers or names changed, reuse that answer now.
4. **Translate.** The AI model is Meta's NLLB-200, the 600-million-parameter version, shrunk to 582 MB so it runs
   on a normal laptop processor. It translates all the sentences of a screen or document together, because that is
   faster.
5. **Put things back.** Peel off the stickers and put the original pieces back where they belong. Then fix small
   quirks we measured:
   - The model sometimes turns a colon into an Indian-script symbol.
   - Hindi needs its own full stop (।).
   - Some Malayalam letters come out in an old split form.

   Last, apply the glossary's after-translation fixes.
6. **Check the work.** Is every sticker back exactly once?
   - If not, try again with a different style of sticker.
   - If that fails, translate the sentence in pieces and show it in amber.
   - If it still fails, show it in red for a human.

   A broken sentence is never hidden, and a sticker is never silently dropped.
7. **Remember.** Save the result, but only if the check was clean, so the next time is instant.

There is also an optional **confidence score**. LinguaGrid translates its answer back into English and measures how
close that is to the original, from 0 to 100.

The Translate tab has a **Compare** switch with three columns side by side:
- **Raw NLLB:** the bare model, none of the steps.
- **Glossary off:** stickers and checks, but no glossary and no memory.
- **LinguaGrid:** all seven steps.

Judges can see exactly what each layer adds.

## The numbers (measured on this laptop: Intel Core Ultra 5, no graphics card)

| What | Result |
|---|---|
| Languages | 6: English, Hindi, Malayalam, Tamil, Arabic, Swahili |
| Speed | about **0.15 s per sentence** when sentences are translated together (0.12–0.19 s depending on the language). A single sentence on its own takes about 0.5 s. Loading the model takes under a second. |
| Protected pieces kept | **85 of 85**: 17 protected pieces (placeholders, numbers with units, money, codes, tags) in 10 test sentences × 5 languages. The first try kept 82. The retry with different stickers rescued the other 3, so the amber split step was never needed. |
| Raw model on `Hello {{customer}}, SolYield detected a fault on your Sungrow inverter.` | broke `{{customer}}` in all 5 languages: Hindi `{{ग्राहक}}`, Swahili `mteja}}`, and dropped it in Malayalam, Tamil and Arabic. LinguaGrid keeps it in all 5. |
| Offline proof (`scripts/offline_check.py`) | **16 of 16 checks passed, 0 network attempts.** Every internet connection is blocked inside the program, then the whole demo runs: all three translate modes, app strings, chat, templates, Word and HTML documents, the web page and the phone page. It also checks that the built web app has no internet links and that all 44 font files are saved for offline use. |
| Filling a template | under 0.1 s for all six languages (measured 9–96 ms per template), no AI model call |
| Automated tests | **224 tests** (190 of them run in about 30 s without the AI model) |
| Phone unplug test | passed on a Samsung S24. With the cable pulled, the page reloaded, Arabic flipped right-to-left, and Malayalam and Tamil drew correctly. |

## Why offline matters to SolYield

Technicians work on rooftops and remote solar farms with weak signal. Customer data stays on the device. There is no
per-word bill from a paid translation service.

Today the engine runs on the laptop. The phone reaches it over a USB cable or the phone's hotspot, and it keeps the
translated app text and reports saved on the phone, so it still works after it's disconnected. Running the model on
the phone itself is the next step, and it has already been shown to work: the open-source RTranslator app runs NLLB
on Android phones.

## What I reused and what I built

**Reused (open source):**
- The NLLB-200 AI model from Meta, and CTranslate2 to run it fast on a CPU.
- Ideas and code from DesktopTranslator (MIT licence) for loading the model, splitting Indian-language sentences
  and calling the language-ID model.
- fastText's language-ID model.
- Libraries for Word files, web pages, sentence splitting and local number and date formats (python-docx,
  BeautifulSoup, pysbd, Indic NLP Library, Babel).
- The Noto fonts, React and FastAPI.

**Built for this hackathon:**
- The seven-step safety pipeline with its retry ladder.
- The solar glossary and 60 human-approved translations in the memory: 56 from the native review of Malayalam
  (40), Hindi (9) and Tamil (7), plus 2 Arabic and 2 Swahili fixes of obvious model mistakes (such as "a
  technician will visit me") that no native speaker has checked yet.
- The format handling for app files, chat, web pages, Markdown, Word documents and templates.
- Local number, money and date formatting, including our own Indian 1,25,000 grouping.
- The translation memory.
- The six-tab web app, the offline phone page (`/m`, installable from Chrome), the offline proof script and the
  tests.

## Honest limits and what comes next

- **Licence.** The NLLB model is for non-commercial use only (CC-BY-NC 4.0). It is fine for a prototype but not for
  production. The engine is built so the model can be swapped. For production, Mozilla's Firefox Translations models
  (MPL-2.0) or Google's TranslateGemma are candidates.
- **Review.** Malayalam, Hindi and Tamil were checked by a native speaker, and their corrections are in the memory.
  **Arabic and Swahili have not been reviewed by a native speaker.** That includes the Arabic "inverter" rule.
- **Weak spots.** Short button labels ("Mark as resolved") and rare technical sentences are the model's weakest
  spot. They still need a human. The red flags, the Compare view and the memory make that review fast.
- **The phone does not translate or fill in templates.** It shows the translated app screens and the reports with
  their example values. Filling a report with new numbers happens on the laptop. Word templates are not stored on
  the phone. A native React Native (Expo) app was planned but not built. The phone page uses the same language
  files a React Native app would download.
- **Smaller gaps:**
  - The translated Word files have not been opened in Microsoft Word yet, and the text of links inside Word files
    stays in English.
  - Hindi typed in English letters ("Hinglish") is not supported.
  - Uploaded documents are kept in memory and are lost on restart.
- **Next:**
  - Run the engine on the phone itself.
  - Swap in a model with a commercial licence.
  - Get Arabic and Swahili reviewed.
  - Add voice (the other challenge track).
  - Learn glossary terms from SolYield's own past documents.

## Questions the judges may ask

**"Isn't this just Google Translate / NLLB?"** The model is one of seven steps. Turn on Compare and show the raw
output next to ours. The raw model broke `{{customer}}` in all five languages and read "plant yield" as a crop
harvest. Ours didn't.

**"Why NLLB and not a bigger model like an LLM?"** It covers all six languages, it's 582 MB, and it runs on a laptop
CPU at about 0.15 s per sentence. A 4-billion-parameter language model is better at context but much slower without
a graphics card. The model can be swapped later without touching the other steps.

**"How do you know the translations are right?"** Three ways:
- The checker makes sure nothing that must survive goes missing.
- An optional confidence score translates the result back to English and compares it.
- Human corrections go into the memory and always win.

A native speaker reviewed Malayalam, Hindi and Tamil. Arabic and Swahili still need one.

**"How would this go into our React Native app?"** LinguaGrid produces one language file per language, in the
format React Native apps already use (i18next JSON). An app downloads it once from `/api/bundles/{lang}` and works
offline from then on. The phone page `/m` does exactly that today. A dedicated Expo app is the next step.

**"What happens with Arabic?"** Text is marked right-to-left so the layout flips. Names and numbers filled into an
Arabic report are kept in the right order. You can choose Arabic-Indic digits (٠-٩). The phone preview and the phone
page show it.

**"Does it really work offline?"** Run `scripts/offline_check.py`. It blocks every internet connection inside the
program and runs the whole demo: 16 of 16 checks pass, with 0 network attempts. Or pull the Wi-Fi and try it.

**"What did AI write and what did you do?"** I used AI coding agents to write code fast. I chose the model after
testing it, found the failure cases myself, designed the seven steps and the glossary from those failures, reviewed
the Malayalam, Hindi and Tamil output, and I can walk through any file.
