# Official rules from the organisers

These win over CLAUDE.md where they differ. Sources: `Guidelines.docx` (organiser document, not in the repo; "Hardware & compute guidelines",
converted verbatim below), the Challenge 1 application-form text and the organisers' 12 Dec announcement.
Detailed submission guidelines arrive at the hackathon start (13 Dec 2026, 08:30 IST): paste them at the bottom.

---------------------------------------------------------------------------------------------------------------------
## A. Hardware & compute guidelines (verbatim from Guidelines.docx)

Hardware & compute guidelines
For participants in both online developer challenge tracks
You do not need a high-end laptop, a dedicated GPU or paid AI services to participate. The challenge rewards your engineering approach, not the computing power you own.
## 1. What you need to participate
- Access to a laptop or desktop computer with a modern web browser.
- Internet access for online participation, initial downloads and submission.
- For the voice track, access to a microphone (a built-in microphone or headset is sufficient).
An older or lower-specification laptop is welcome. There is no prescribed processor generation, minimum RAM cutoff or GPU requirement for registration. If you have 8 GB RAM, local experimentation with compact models is generally a reasonable starting point; 16 GB may make development more comfortable. These are suggestions, not eligibility criteria.
## 2. Using a lightweight laptop
If your computer struggles to load or train models locally, you may use free third-party computing environments for coding, model experimentation, fine-tuning, conversion and testing. You can then export your model and submit a reproducible offline application for evaluation on the common judging hardware.
## 3. Free development resources
Google Colab — Browser-based Python notebooks with free CPU and limited GPU access when available. Open platform
Kaggle Notebooks — Preconfigured notebooks for model development, training, conversion and benchmarking, with quota-based accelerator access. Open platform
GitHub Codespaces — Browser-based coding environment for developers who prefer not to install a full local toolchain; personal accounts include limited free usage. Open platform
Free usage is subject to provider quotas, eligibility and availability. Check access before the event, save your work regularly and stay within free limits. No paid subscription is required to compete.
## 4. Fine-tuning is optional
You may use pretrained models and improve results through glossaries, translation memory, placeholder protection, vocabulary prompting, pronunciation rules, preprocessing or model optimization. Training from scratch is not expected. Fine-tuning earns credit only when it delivers measurable improvements; access to GPU resources is not a judging criterion. If you use fine-tuning, include the fine-tuning code (scripts or notebooks) with your submission so the approach can be reproduced.
## 5. Development versus final inference
Download models and runtime assets in advance. The submitted application must work after external network access is disabled. A local static file server is allowed, but it must not execute AI inference. Models, voice assets and dependencies must permit the intended commercial use and redistribution.
Build with the resources you have. Demonstrate what your solution can do.
| During development — permitted — Cloud notebooks, remote coding environments, GPU training, model conversion and evaluation. | Final solution — required — All translation, speech recognition and synthesis run on the local device. No remote inference, proprietary AI engines or paid inference APIs. |

---------------------------------------------------------------------------------------------------------------------
## B. Challenge text and announcement (summary, from OVERNIGHT_PLAN.md section 1)

> Pre-brief application text, kept for the record. It lists Arabic and Swahili; the official brief (section C) scopes the event to Malayalam + Hindi (+ Tamil optional), and LinguaGrid offers only those.

### 1a. Challenge 1 (application form, Dec 2026)
Open-source, OFFLINE multilingual translation engine for English, Hindi, Malayalam, Tamil, Arabic, Swahili.
Intelligent localization of application interfaces, chatbot conversations, static content and structured templates
(forms, reports, proposals): customize, translate, preserve formatting, save reusable templates. On-device AI only,
no paid APIs or cloud inference, potential integration into Android and iOS apps (React Native).

### 1b. "Hardware & compute guidelines" (Guidelines.docx, an organiser document kept outside the repo; its text is verbatim in section A)
Key binding sentences:
- "All translation, speech recognition and synthesis run on the local device. No remote inference, proprietary AI
  engines or paid inference APIs."
- "Download models and runtime assets in advance. The submitted application must work after external network access
  is disabled."
- **"A local static file server is allowed, but it must not execute AI inference."**
- **"Models, voice assets and dependencies must permit the intended commercial use and redistribution."**
- "You may use pretrained models and improve results through glossaries, translation memory, placeholder protection,
  vocabulary prompting, pronunciation rules, preprocessing or model optimization." (= exactly our approach)
- "Fine-tuning earns credit only when it delivers measurable improvements … If you use fine-tuning, include the
  fine-tuning code." (We do NOT fine-tune. We must still show measurable improvements from our pipeline.)
- "…submit a reproducible offline application for evaluation on the common judging hardware."
- 8 GB RAM is called "generally a reasonable starting point", 16 GB "more comfortable" — suggestions, not cutoffs.

### 1c. Organiser announcement, 12 Dec
AI coding tools are encouraged without restriction. "Participants are responsible for understanding, validating and
ensuring the quality of their final implementation." "The technical constraints specified in the respective problem
statements, including offline inference and open-source model requirements, continue to apply."
Hackathon starts 13 Dec 08:30; submission guidelines and other details are shared then.

---------------------------------------------------------------------------------------------------------------------
## C. Official event brief, rubric and submission guide (released 13 Dec 08:30)

Sources (in `event_docs/`, git-ignored): `SolYield_Challenge_1_Content_Localization_Two_Phase.pdf` (brief),
`SolYield_Hackathon_Submission_Guide.pdf`, `SolYield_Hackathon_Terms_and_IP_Assignment.docx`, starter kit README.
Key rules quoted or closely summarised. **Section C wins over A and B.**

### C1. Languages and scope
- "Implement Malayalam plus at least one of Hindi, Tamil or Swahili. Both directions are required for each chosen
  regional language (at least four directions). A third regional language is optional. Manual source/target
  selection is sufficient." → LinguaGrid: ml + hi required, ta optional third.
- "A simple local browser application is sufficient. No AI chatbot, … speech …, forms, authentication, database,
  tenant management or native mobile app is required."

### C2. Phase 1 — proposal localization (25 marks)
- Import any of 5 templates + any of 10 customers; ONE renderer for all templates.
- Translate headings, paragraphs and missing category labels with the local engine; preserve `{{placeholders}}`.
- Edit at least one paragraph and one category label with a regional keyboard; preview; save/export the translated
  template and the dictionary separately by locale; reopen them.
- Render the same saved variant for a different customer without re-translating approved text; keep the original
  JSON intact; never overwrite manual edits. Render with the model unloaded.
- "Changing 25.5 kWp to 150 kWp must not trigger new inference."
- Kit README: line = quantity × unitPrice; subtotal = Σ included lines; discount = subtotal × discountPercent/100;
  tax = (subtotal − discount) × taxPercent/100; total = subtotal − discount + tax; round line totals, discount, tax to
  2 dp (half-up recommended); exclude battery_inspection when hasBattery is false; currency is formatting, no
  conversion. Variants keyed by template ID, source version and locale, separate from customer JSON.

### C3. Phase 2 — free-text translation (50 marks)
- Playground: paste/import UTF-8 text, choose source/target, select domain context, show translation with measured
  latency; short messages and multi-sentence passages; same engine as Phase 1.
- Context-on vs context-off on the same input; "the context must actually influence interpretation".
- "Preserve numbers, signs, units, percentages, dates, names, site IDs, alarm codes, negation, conditional
  instructions and energy-flow direction. Flag missing or altered protected values and allow correction or explicit
  source-text fallback; never silently use cloud inference."
- §9 examples: "The string is damaged." (solar: PV circuit; sewing: thread/cord) · "The charge is too high."
  (billing: fee; battery: charge level) · "The plant stopped operating." (solar installation) · "Grid export was
  125.4 kWh." (energy supplied to grid) · "Do not restart until the fault is resolved." (keep prohibition + condition).
- "Use editable domain-specific dictionaries for solar/electrical, battery, service, billing and general text. …
  Do not blindly replace words or apply solar terminology to unrelated content."
- Public samples T01–T05: use as sources only; "Do not use the parallel sample output as an inference input."
  Judges use unseen technical and non-technical text. Optional chunk mode (buffer incomplete numbers/units/words).

### C4. Common engineering (25 marks)
- Separately selectable pack per language (config, glossary, categories, model dependencies); install one, test both
  directions, repeat; remove one without breaking the other or deleting saved content; shared weights installed once.
- Module: `translate({text, sourceLanguage, targetLanguage, context}) → {text, warnings, metrics}`; UI, template
  rendering, model adapters and local storage separate. Pack manifest: language, directions, version, model/tokenizer
  paths, dependencies, sizes, SHA-256, licences.
- "All scored inference must run inside the device browser or a native application with internet disabled. A local
  server may serve static files, not execute inference." No paid API, cloud inference or cloud fallback. All weights,
  libraries and dependencies must permit commercial use and redistribution in a closed-source app; disclose
  obligations. AI coding tools allowed with disclosure.
- Mobile: portable assets (ONNX/GGUF), credible React Native path with Expo development builds + Hermes; verify model,
  tokenizer, operators, pre/post-processing, decoding; "No claim of proven mobile performance without device testing."
- §15 measurement: ≥5 short messages + ≥2 multi-sentence passages per required direction; baseline vs customized on
  identical inputs/hardware/settings; uncached warm median/P95 end-to-end latency (incl. pre-processing and
  validation), cold init, installed/download size, runtime size, peak incremental memory. No artificial delays or
  cached outputs. Stretch: <200 ms short, <500 ms paragraph, <500 MB model assets, <1 GB incremental peak memory.

### C5. Rubric (100)
| Criterion | Marks | How assessed |
|---|---|---|
| Phase 1 proposal localization | 25 | translation/edit/preview 8; save/reuse 7; data integrity + rendering 10 |
| Phase 2 translation quality | 20 | meaning + fluency, all four directions; native review |
| Phase 2 domain context | 15 | technical accuracy 7; context contrast 6; editable glossary 2 |
| Phase 2 critical information | 10 | values, units, IDs, semantic safeguards |
| Phase 2 generalization | 5 | unseen unrelated text without domain distortion |
| Latency and efficiency | 15 | uncached latency 8; model size 4; memory 3 |
| Modularity and packs | 10 | independent packs 5; reusable mobile-ready module 4; third language or chunking 1 |
Not eligible: fabricated outputs, undisclosed remote inference, ineligible licences, late submission. No UI design marks.

### C6. Submission (guide)
- Deadline 20:30 IST; dev finished by 20:00 (EVENT_PLAN: by 18:30). Google Form: participant info, GitHub repo +
  final commit SHA, declarations (9). Drive folder `SolYield_Hackathon_FullName` ("Anyone with the link – Viewer"):
  Source_Code.zip (≤100 MB, same revision as the SHA; no models/node_modules/venv/caches/secrets), Demo_Video.mp4
  (≤5 min, real inference, offline shown), Custom_Models.zip only if models were modified/converted by us,
  Written_Assessment.pdf (handwritten 20:00–20:25, own source code only, no AI).
- Repo must include: source + reusable engine modules, README (install, model download, run), lockfiles,
  architecture + React Native/Expo/Hermes approach, model names/versions/links/configs/licences, baseline vs
  customized benchmarks (size, memory, response time, hardware, method), sample data/dictionaries/templates.
- Public quantized models need no upload: give exact URLs, versions, configs, licences.

### C7. Terms (disclosure duties)
- Disclose material use of third-party code, AI-generated content, models, datasets and pre-existing work
  (Background IP stays with its owner; Organiser gets a non-exclusive licence to it). Disclose source, version,
  licence, notices, attribution and redistribution obligations of third-party materials; nothing non-commercial or
  copyleft-incompatible without approval. "New IP" created for the event is assigned to the Organiser.
