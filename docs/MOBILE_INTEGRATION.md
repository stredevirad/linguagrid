# Mobile integration path: React Native + Expo development build + Hermes

**Status, honestly:** nothing in this document has been run on a phone. LinguaGrid's scored engine runs on the
desktop (Windows 11, Python, CTranslate2). This is the integration path we would follow, with the parts that already
carry over unchanged marked as such. No mobile latency, size or memory numbers are claimed. Desktop numbers
(evidence/benchmark.md) are not mobile numbers.

`mobile/` has only an unmodified Expo scaffold (Expo SDK 58, React Native 0.88, `npx create-expo-app`). No engine
code is in it yet.

## 1. Target stack

| Layer | Choice | Why |
|---|---|---|
| App shell | Expo **development build** (`expo-dev-client`, `npx expo prebuild`) | Expo Go cannot load custom native modules; a dev build can |
| JS engine | **Hermes** (React Native's default) | No WebAssembly in Hermes, so the tokenizer and the model must be native (see 3 and 4) |
| Inference | **ONNX Runtime Mobile** via `onnxruntime-react-native` (MIT) | Official RN binding; Expo config plugin `"plugins": ["onnxruntime-react-native"]` in app.json, then `npx expo prebuild` |
| Model | IndicTrans2 distilled 200M, en-indic and indic-en, exported to ONNX (encoder + decoder with KV cache), int8 dynamic quantisation | MIT weights (ai4bharat). The same model family as the desktop (CTranslate2 conversion of the same checkpoints) |
| Storage | `expo-file-system` (pack folders in the app's document directory), `expo-crypto` (SHA-256) | Same pack layout and SHA-256 manifest as packs/<locale>/pack.json |

## 2. What carries over unchanged (data, not code)

- **Language packs**: `packs/<locale>/pack.json`, `glossary.json`, `categories.json` and `domains.json` are plain
  JSON. A phone would import the same folder/zip and check the same SHA-256 values (`resources` in pack.json).
- **Shared assets once**: `packs/assets.json` lists the two model assets once, and each pack lists `dependencies`.
  Removing a pack deletes an asset only when no installed pack still needs it. Same rule as engine/packs.py.
- **Phase 1 data**: templates, customers, variants (`data/proposals/variants/...`) and dictionaries are JSON. A phone
  can render an approved proposal without any model. That rendering is the part of the product that needs no AI on
  the device.

## 3. What must be ported (pure logic, small and deterministic)

These Python modules are plain functions with no model inside. Port them to TypeScript one to one, with the same unit
tests as fixtures:

| Python | Lines of logic | Notes for TS |
|---|---|---|
| engine/proposals.py `totals`, `render` | ~150 | Use a decimal library (e.g. decimal.js, MIT) for HALF-UP; never JS floats for money |
| engine/locale_fmt.py | ~100 | `Intl.NumberFormat('en-IN')` gives lakh grouping. Hermes ships Intl on Android/iOS, but check date month names for ml/hi/ta on a device. Fallback: our own tables |
| engine/protect.py, validate.py, postfix.py | ~400 | Regexes; JS lookbehind is supported by Hermes |
| engine/context.py, safeguards.py | ~300 | Read the same domains.json cue lists |
| script unification (indictrans2_ct2.py `to_devanagari` / `from_devanagari`) | ~40 | Indic Unicode blocks are offset-aligned; plus the chillu expansion table |

## 4. What needs native work (the real risk)

1. **ONNX export of IndicTrans2 200M.** Export encoder and decoder (with past key/values) from the official
   checkpoints with `torch.onnx` / Hugging Face Optimum. Then `onnxruntime.quantization.quantize_dynamic` to int8.
   Expected size is about 210 M parameters per direction, so very roughly 0.2-0.25 GB int8 per direction. This is an
   estimate from the parameter count, not measured. Check: ONNX vs CTranslate2 outputs on the T01-T05 sources must
   match closely before shipping.
2. **SentencePiece on Hermes.** There is no WASM, so a small native module (C++ sentencepiece behind a JSI/Turbo
   module) or a pure-TS unigram tokenizer that reads the same `model.SRC` / `model.TGT` files. Test: the token IDs
   must equal the desktop's for all evaluation sentences.
3. **Decoding loop in TS.** Beam 2 (or greedy for speed) over `InferenceSession.run` with the KV cache, max length
   2x input + 16 (same cap as desktop), and the `[src_tag, tgt_tag]` prefix.
4. **Memory.** Load one direction at a time and unload on background (`AppState`), as `unload()` does on desktop.

## 5. Verification plan (not done)

1. A dev build on one Android phone (Pixel/Samsung, arm64) that runs the ONNX encoder+decoder on one sentence offline
   (airplane mode).
2. Token-ID equality tests for the tokenizer port; output equality (or chrF ≥ 95 vs desktop) on T01-T05.
3. Measure on the device: cold load, warm median/P95 per sentence, peak memory (Android Studio profiler), app + pack
   size. Report them separately from desktop numbers.
4. iOS: the same dev build on a physical iPhone (no simulator numbers).

## 6. Why not other routes

- **ML Kit / cloud APIs**: excluded by the rules (proprietary, paid or online).
- **CTranslate2 on mobile**: there is no maintained React Native binding. ONNX Runtime Mobile is the supported
  cross-platform runtime.
- **Running the desktop engine on a laptop server for the phone**: server-side inference is not allowed.
