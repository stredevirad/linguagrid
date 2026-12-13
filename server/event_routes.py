"""Routes for the Challenge 1 features: Phase 2 translate (engine/api.py), language packs, model status/unload.

They are thin wrappers - every decision is in engine/ (api.py, packs.py, context.py, safeguards.py). In the submitted
desktop app they are called in memory through the pywebview bridge (app_desktop.py); no socket serves them.

  POST   /api/v2/translate              engine.api.translate request -> {text, warnings, metrics, segments, ...}
  GET    /api/packs                     installed + available packs, manifest info, missing model assets
  POST   /api/packs/import              {path} folder or .zip  -> manifest   (local file, never a download)
  POST   /api/packs/{locale}/activate   {active: bool}
  DELETE /api/packs/{locale}            remove the pack; saved proposals/dictionaries and shared models are kept
  GET    /api/model                     which model assets are loaded, calls so far
  POST   /api/model/unload              free both models (Phase 1: proposals still render)
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from engine import api as engine_api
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


class PackImport(BaseModel):
    path: str


class PackActivate(BaseModel):
    active: bool = True


@router.post("/v2/translate")
def translate_v2(req: TranslateV2, request: Request, packs: PackManager = Depends(get_packs)) -> dict:
    backend = get_backend(request)
    return engine_api.translate(req.model_dump(), backend=backend, packs=packs)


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
