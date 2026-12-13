"""Default backend: IndicTrans2 distilled 200M (AI4Bharat, MIT licence), two CTranslate2 models, run on the CPU.

Models (downloaded by scripts/setup_models.py, listed once in packs/assets.json, shared by every language pack):
  en-indic  English -> Hindi / Malayalam / Tamil  (adalat-ai/ct2-rotary-indictrans2-en-indic-dist-200M @ ee04de9)
  indic-en  Hindi / Malayalam / Tamil -> English  (adalat-ai/ct2-rotary-indictrans2-indic-en-dist-200M @ 524aade)
The files on disk hold float weights; CTranslate2 quantises them to int8 in memory when loading (compute_type="int8").

How one translation is made (the IndicTrans2 recipe; logic follows AI4Bharat's IndicTrans2 inference engine and
IndicTransToolkit's IndicProcessor, both MIT - credited in the README):
  source tokens = [src_tag, tgt_tag] + SentencePiece(model.SRC) pieces of the text     tags: eng_Latn, hin_Deva, ...
  output        = SentencePiece(model.TGT).decode(first hypothesis)
SCRIPT UNIFICATION: the model reads and writes Indic text in DEVANAGARI script. So
  ml/ta -> en : the Malayalam/Tamil input is transliterated to Devanagari first (after expanding Malayalam atomic
                chillus such as ൽ into consonant + virama, because the transliterator does not map them - measured);
  en -> ml/ta : the Devanagari output is transliterated back; the danda । (which the transliterator leaves as it is)
                becomes ".", and native digits become 0-9 (Malayalam and Tamil text normally uses 0-9).
  Hindi needs neither.
This is part of using the model at all, so it also happens in the "raw" baseline. Everything else the engine adds
(protection, spacing fixes, glossary, context, safeguards) is NOT done here - see engine/pipeline.py.

Models load lazily, per direction, on first use; unload() frees them (Phase 1 shows proposals still render).
"""
from __future__ import annotations

import os
import re
import threading
import time
from pathlib import Path

import ctranslate2
import sentencepiece as spm
from indicnlp.normalize.indic_normalize import IndicNormalizerFactory
from indicnlp.transliterate.unicode_transliterate import UnicodeIndicTransliterator

from engine import langs

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "models"
ASSET_DIRS = {"en-indic": "indictrans2-en-indic-dist-200M-ct2", "indic-en": "indictrans2-indic-en-dist-200M-ct2"}
REVISIONS = {"en-indic": "ee04de9a86e42920ac310a0fe5a1505c85671b68",
             "indic-en": "524aade4f724dccbc6cd5ffb5e3c5c832a2baee4"}
CACHE_ID = f"indictrans2-200m@{REVISIONS['en-indic'][:7]}+{REVISIONS['indic-en'][:7]}"
SUPPORTED = ("en", "hi", "ml", "ta")

# Tuned on the Core Ultra 5 125H: evidence/it2_tuning.md. Environment variables override them.
# Measured grid beam 1/2/4 x threads 2/4/6/8: 6 threads fastest; beam 1 visibly worse (drops "please", misspells
# അലാറം, Hindi word order), beam 2 ~ beam 4 in quality and faster.
DEFAULT_BEAM = int(os.environ.get("LINGUAGRID_BEAM") or 2)
DEFAULT_INTRA_THREADS = int(os.environ.get("LINGUAGRID_THREADS") or min(6, os.cpu_count() or 4))
MAX_DECODING_LENGTH = 256
MAX_BATCH_SIZE = 16

# Malayalam atomic chillus -> consonant + virama (the transliterator only maps the shared Brahmic range).
_CHILLU_EXPAND = str.maketrans({"ൺ": "ണ്", "ൻ": "ന്", "ർ": "ര്", "ൽ": "ല്", "ൾ": "ള്", "ൿ": "ക്"})
_JOINERS = re.compile("[‌‍]")
_DANDA = re.compile(r"\s*[।॥]+")
_NATIVE_DIGITS = str.maketrans("൦൧൨൩൪൫൬൭൮൯௦௧௨௩௪௫௬௭௮௯", "0123456789" * 2)
_NUKTA = {"ml": "഼", "ta": "஼"}  # Devanagari nukta transliterated into a script that has no nukta


# Curly quotes are folded to ASCII for the model input (pasted and Word text is full of them).
QUOTE_FOLD = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "«": '"', "»": '"'})


class ModelMissingError(FileNotFoundError):
    """A model asset is not installed. Raised instead of ever touching the network."""


def asset_for(src: str, tgt: str) -> str:
    """Which of the two models translates src -> tgt."""
    return "en-indic" if src == "en" else "indic-en"


def to_devanagari(text: str, lang: str) -> str:
    """Malayalam/Tamil text -> Devanagari script (what the model reads). Hindi/English unchanged."""
    if lang in ("ml", "ta"):
        if lang == "ml":
            text = _JOINERS.sub("", text.translate(_CHILLU_EXPAND))
        return UnicodeIndicTransliterator.transliterate(text, lang, "hi")
    return text


def from_devanagari(text: str, lang: str) -> str:
    """Devanagari model output -> Malayalam/Tamil script. Danda -> '.', native digits -> 0-9, stray nukta removed."""
    if lang in ("ml", "ta"):
        text = UnicodeIndicTransliterator.transliterate(text, "hi", lang)
        text = _DANDA.sub(".", text).translate(_NATIVE_DIGITS).replace(_NUKTA[lang], "")
    return text


class IndicTrans2Backend:
    """Two IndicTrans2 models behind the TranslationBackend interface (translate_batch)."""

    name = "IndicTrans2 distilled 200M · int8 · CTranslate2 (CPU)"
    cache_id = CACHE_ID
    # Measured (evidence/marker_survival_it2.txt): ZZ0ZZ 81/84 kept, #0 78/84, [0] 68/84. Primary, then retry.
    marker_styles = ("zz", "hash")

    def __init__(self, models_dir: Path | str = MODELS, beam_size: int = DEFAULT_BEAM,
                 intra_threads: int = DEFAULT_INTRA_THREADS, warm_up: bool = False) -> None:
        self.models_dir = Path(models_dir)
        self.beam_size = beam_size
        self.intra_threads = intra_threads
        self._models: dict[str, tuple[ctranslate2.Translator, spm.SentencePieceProcessor,
                                      spm.SentencePieceProcessor]] = {}
        self._normalizers: dict[str, object] = {}
        self._lock = threading.RLock()
        self.calls = 0           # translate_batch calls that reached a model (tests count these)
        self.sentences = 0       # sentences the models translated
        self.load_seconds: dict[str, float] = {}
        self.last_model_ms = 0.0  # time spent inside the model during the last call
        if warm_up:
            for asset, (s, t) in (("en-indic", ("en", "hi")), ("indic-en", ("hi", "en"))):
                if self.is_installed(asset):
                    self.translate_batch(["The solar site is online."] if s == "en" else ["सौर साइट चालू है।"], s, t)
            self.calls = self.sentences = 0

    # ---- loading -------------------------------------------------------------------------------------------
    def asset_path(self, asset: str) -> Path:
        return self.models_dir / ASSET_DIRS[asset]

    def is_installed(self, asset: str) -> bool:
        p = self.asset_path(asset)
        return all((p / f).exists() for f in ("model.bin", "vocab/model.SRC", "vocab/model.TGT"))

    def loaded(self) -> list[str]:
        """Asset ids currently in memory."""
        return list(self._models)

    def load(self, asset: str):
        """Load one model (if not loaded yet) and return (translator, sp_src, sp_tgt)."""
        with self._lock:
            if asset not in self._models:
                if not self.is_installed(asset):
                    raise ModelMissingError(
                        f"Model '{asset}' is not installed in {self.asset_path(asset)}. Install it while online with "
                        f"scripts/setup_models.py (or --offline-models). LinguaGrid never downloads at runtime.")
                p = self.asset_path(asset)
                t0 = time.perf_counter()
                tr = ctranslate2.Translator(str(p), device="cpu", compute_type="int8", inter_threads=1,
                                            intra_threads=self.intra_threads)
                sp_src = spm.SentencePieceProcessor(model_file=str(p / "vocab" / "model.SRC"))
                sp_tgt = spm.SentencePieceProcessor(model_file=str(p / "vocab" / "model.TGT"))
                self._models[asset] = (tr, sp_src, sp_tgt)
                self.load_seconds[asset] = time.perf_counter() - t0
            return self._models[asset]

    def unload(self, asset: str | None = None) -> None:
        """Free one model, or both. Translation loads them again when needed."""
        with self._lock:
            for a in [asset] if asset else list(self._models):
                self._models.pop(a, None)

    # ---- translating ---------------------------------------------------------------------------------------
    def _normalize(self, text: str, lang: str) -> str:
        if lang == "en":
            return text
        if lang not in self._normalizers:
            self._normalizers[lang] = IndicNormalizerFactory().get_normalizer(lang)
        return self._normalizers[lang].normalize(text)

    def translate_batch(self, texts: list[str], src: str, tgt: str) -> list[str]:
        """Translate texts from src to tgt (en<->hi/ml/ta). Texts with no letters come back unchanged."""
        return [h[0] for h in self._translate(texts, src, tgt, self.beam_size, 1)]

    def translate_nbest(self, texts: list[str], src: str, tgt: str, n: int = 4) -> list[list[str]]:
        """The n best translations per text (beam search with beam n). Used only by the auto-repair step
        (engine/api.py) for a sentence the safeguards flagged, so clean sentences never pay for it."""
        return self._translate(texts, src, tgt, max(n, self.beam_size), n)

    def _translate(self, texts: list[str], src: str, tgt: str, beam: int, n: int) -> list[list[str]]:
        for code in (src, tgt):
            langs.get(code)
            if code not in SUPPORTED:
                raise ValueError(f"IndicTrans2 does not translate {code!r} here; installed languages: {SUPPORTED}")
        if (src == "en") == (tgt == "en"):
            raise ValueError("One side must be English (en<->hi/ml/ta)")
        outputs = [[t] for t in texts]
        todo = [i for i, t in enumerate(texts) if any(ch.isalpha() for ch in t)]
        if not todo:
            return outputs
        asset = asset_for(src, tgt)
        src_tag, tgt_tag = langs.to_flores(src), langs.to_flores(tgt)
        with self._lock:
            tr, sp_src, sp_tgt = self.load(asset)
            batch = []
            for i in todo:
                text = to_devanagari(self._normalize(texts[i].strip().translate(QUOTE_FOLD), src), src)
                batch.append([src_tag, tgt_tag] + sp_src.encode(text, out_type=str))
            t0 = time.perf_counter()
            # a translation is rarely > 2x the source in tokens; the cap stops a confused retry from looping to 256
            limit = min(MAX_DECODING_LENGTH, 2 * max(len(b) for b in batch) + 16)
            results = tr.translate_batch(batch, beam_size=beam, num_hypotheses=n, max_decoding_length=limit,
                                         max_batch_size=MAX_BATCH_SIZE)
            self.last_model_ms = (time.perf_counter() - t0) * 1000
            self.calls += 1
            self.sentences += len(batch)
        for i, r in zip(todo, results):
            outs = []
            for hyp in r.hypotheses:
                out = from_devanagari(sp_tgt.decode(hyp), tgt).strip()
                if "\u2047" in out and "?" in texts[i]:  # "⁇" = unknown piece; measured: the source's "?" (hi -> en)
                    out = re.sub(r"\s*\u2047", "?", out)
                outs.append(out)
            outputs[i] = outs
        return outputs
        asset = asset_for(src, tgt)
        src_tag, tgt_tag = langs.to_flores(src), langs.to_flores(tgt)
        with self._lock:
            tr, sp_src, sp_tgt = self.load(asset)
            batch = []
            for i in todo:
                text = to_devanagari(self._normalize(texts[i].strip().translate(QUOTE_FOLD), src), src)
                batch.append([src_tag, tgt_tag] + sp_src.encode(text, out_type=str))
            t0 = time.perf_counter()
            # a translation is rarely > 2x the source in tokens; the cap stops a confused retry from looping to 256
            limit = min(MAX_DECODING_LENGTH, 2 * max(len(b) for b in batch) + 16)
            results = tr.translate_batch(batch, beam_size=self.beam_size, max_decoding_length=limit,
                                         max_batch_size=MAX_BATCH_SIZE)
            self.last_model_ms = (time.perf_counter() - t0) * 1000
            self.calls += 1
            self.sentences += len(batch)
        for i, r in zip(todo, results):
            out = from_devanagari(sp_tgt.decode(r.hypotheses[0]), tgt).strip()
            if "\u2047" in out and "?" in texts[i]:  # "⁇" = unknown piece; measured: the source's "?" (hi -> en)
                out = re.sub(r"\s*\u2047", "?", out)
            outputs[i] = out
        return outputs
