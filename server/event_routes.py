"""Routes for the Challenge 1 features: Phase 2 translate (engine/api.py), language packs, model status/unload.

They are thin wrappers - every decision is in engine/ (api.py, packs.py, context.py, safeguards.py). In the submitted
desktop app they are called in memory through the pywebview bridge (app_desktop.py); no socket serves them.

  POST   /api/v2/translate              engine.api.translate request -> {text, warnings, metrics, segments, ...}
  POST   /api/v2/translate/chunks       optional chunk mode (engine/chunks.py): {chunks[], ...} -> segments in order
  GET    /api/v2/samples                the starter kit's evaluation texts T01-T05, as SOURCE texts for the playground
  GET    /api/v2/chunk-sample           the starter kit's optional_chunks.json (fragments + context)
  GET    /api/packs                     installed + available packs, manifest info, missing model assets
  POST   /api/packs/import              {path} folder or .zip  -> manifest   (local file, never a download)
  POST   /api/packs/{locale}/install    install a pack shipped in packs/ (the "available" list)
  GET    /api/packs/{locale}/files/{name}   domains.json / glossary.json / categories.json of an installed pack
  PUT    /api/packs/{locale}/files/{name}   save an edited file (JSON object; validated before writing)
  POST   /api/packs/{locale}/activate   {active: bool}
  DELETE /api/packs/{locale}            remove the pack; saved proposals/dictionaries and shared models are kept
  GET    /api/model                     which model assets are loaded, calls so far
  POST   /api/model/unload              free both models (Phase 1: proposals still render)
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from engine import api as engine_api
from engine import chunks as engine_chunks
from engine.packs import PackError, PackManager, manager

router = APIRouter(prefix="/api")


def get_packs(request: Request) -> PackManager:
    return getattr(request.app.state, "packs", None) or manager()


def get_backend(request: Request):
    backend = request.app.state.engine.backend
    if backend is None:
        raise HTTPException(503, "The translation models are not installed (run scripts/setup_models.py while online)")
    return backend


class TranslateV2(BaseModel):
    text: str = Field(max_length=50_000)
    sourceLanguage: str
    targetLanguage: str
    context: dict[str, Any] | None = None
    baseline: bool = False


class ChunksV2(BaseModel):
    chunks: list[str] = Field(max_length=2_000)
    sourceLanguage: str
    targetLanguage: str
    context: dict[str, Any] | None = None
    intervalMs: float = 0
    endOfInput: bool = True


class PackImport(BaseModel):
    path: str


class PackActivate(BaseModel):
    active: bool = True


@router.post("/v2/translate")
def translate_v2(req: TranslateV2, request: Request, packs: PackManager = Depends(get_packs)) -> dict:
    backend = get_backend(request)
    return engine_api.translate(req.model_dump(), backend=backend, packs=packs)


@router.post("/v2/translate/chunks")
def translate_chunks(req: ChunksV2, request: Request, packs: PackManager = Depends(get_packs)) -> dict:
    backend = get_backend(request)
    return engine_chunks.run(req.model_dump(), backend=backend, packs=packs)


SAMPLES = Path(__file__).resolve().parent.parent / "sample_content" / "evaluation"


@router.get("/v2/chunk-sample")
def chunk_sample() -> dict:
    """The kit's optional chunk-mode input (fragments, context, interval) - an input, never an expected output."""
    return json.loads((SAMPLES / "optional_chunks.json").read_text(encoding="utf-8"))


@router.get("/v2/samples")
def samples() -> list[dict]:
    """T01-T05 with their suggested context and text per language (used only as inputs to translate)."""
    index = json.loads((SAMPLES / "free_text_samples.json").read_text(encoding="utf-8"))
    out = []
    for s in index["samples"]:
        texts = {lang: (SAMPLES / f).read_text(encoding="utf-8").strip() for lang, f in s["files"].items()
                 if (SAMPLES / f).exists()}
        out.append({"id": s["id"], "title": s.get("title", s["id"]), "context": s.get("context", {}), "texts": texts,
                    "alternateContexts": s.get("alternateContexts", [])})  # never expectedChecks
    return out


@router.get("/packs")
def list_packs(packs: PackManager = Depends(get_packs)) -> dict:
    return {"packs": packs.list_packs(), "active": packs.active_locales(),
            "assets": [{**{k: a[k] for k in ("id", "name", "repo", "revision", "licence", "sizeBytes")},
                        "installed": packs.asset_installed(a["id"])} for a in packs.assets().values()]}


@router.post("/packs/import")
def import_pack(req: PackImport, packs: PackManager = Depends(get_packs)) -> dict:
    try:
        return packs.import_pack(Path(req.path))
    except PackError as e:
        raise HTTPException(400, str(e)) from None


PACK_FILES = ("domains.json", "glossary.json", "categories.json")


def _pack_file(packs: PackManager, locale: str, name: str) -> Path:
    if name not in PACK_FILES:
        raise HTTPException(400, f"Editable pack files: {', '.join(PACK_FILES)}")
    if locale not in packs.installed():
        raise HTTPException(404, f"The {locale!r} pack is not installed")
    return packs.install_dir / locale / name


@router.post("/packs/{locale}/install")
def install_bundled(locale: str, packs: PackManager = Depends(get_packs)) -> dict:
    folder = packs.source_dir / locale
    if not (folder / "pack.json").exists():
        raise HTTPException(404, f"No bundled pack {locale!r} in {packs.source_dir}")
    try:
        return packs.import_pack(folder)
    except PackError as e:
        raise HTTPException(400, str(e)) from None


@router.get("/packs/{locale}/files/{name}")
def get_pack_file(locale: str, name: str, packs: PackManager = Depends(get_packs)) -> Any:
    path = _pack_file(packs, locale, name)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


@router.put("/packs/{locale}/files/{name}")
def put_pack_file(locale: str, name: str, body: dict[str, Any], packs: PackManager = Depends(get_packs)) -> dict:
    """Save an edited dictionary. The regexes in domains.json are compiled first, so a typo is a 400, not a crash."""
    path = _pack_file(packs, locale, name)
    if name == "domains.json":
        try:
            for d in (body.get("domains") or {}).values():
                for sense in d.get("senses", []):
                    re.compile(sense["pattern"])
                    str(sense["rewrite"])
        except (re.error, KeyError, TypeError, AttributeError) as e:
            raise HTTPException(400, f"domains.json: {e}") from None
    path.write_text(json.dumps(body, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"locale": locale, "file": name, "saved": True}


@router.post("/packs/{locale}/activate")
def activate_pack(locale: str, req: PackActivate, packs: PackManager = Depends(get_packs)) -> dict:
    try:
        packs.activate(locale, req.active)
    except PackError as e:
        raise HTTPException(404, str(e)) from None
    return {"locale": locale, "active": req.active}


@router.delete("/packs/{locale}")
def remove_pack(locale: str, packs: PackManager = Depends(get_packs)) -> dict:
    try:
        return packs.remove(locale)
    except PackError as e:
        raise HTTPException(404, str(e)) from None


@router.get("/model")
def model_status(request: Request) -> dict:
    b = request.app.state.engine.backend
    return {"name": getattr(b, "name", None), "loaded": b.loaded() if hasattr(b, "loaded") else [],
            "calls": getattr(b, "calls", None), "sentences": getattr(b, "sentences", None)}


@router.post("/model/unload")
def model_unload(request: Request) -> dict:
    b = request.app.state.engine.backend
    if hasattr(b, "unload"):
        b.unload()
    return model_status(request)
