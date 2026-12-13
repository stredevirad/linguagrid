"""Phase 1 routes (engine/proposals.py). Thin wrappers; in the desktop app they run in memory via the bridge.

  GET  /api/proposals/templates                     [{templateId, title, blocks, ...}] (kit + imported)
  GET  /api/proposals/customers                     [{customerId, customerName, ...}]
  POST /api/proposals/import/{kind}                 kind = templates | customers; body = the JSON
  POST /api/proposals/localize                      {templateId, locale} -> {variant, dictionary, translated, ...}
  GET  /api/proposals/variant/{templateId}/{locale} the variant for the template's current English (404 if none)
  PUT  /api/proposals/variant/{templateId}/{locale} {key, text} -> approved edit
  POST /api/proposals/variant/import                the exported variant JSON
  GET  /api/proposals/english-labels                the English enum labels (sample_content/.../categories.json)
  GET  /api/proposals/dictionary/{locale}           the locale's enum labels (seeded from the pack)
  PUT  /api/proposals/dictionary/{locale}           {dictionary, id, text} -> approved label
  POST /api/proposals/dictionary/import             the exported dictionary JSON
  POST /api/proposals/render                        {templateId, customerId | customer, locale} -> rendered blocks
                                                    (NO model call - works with the model unloaded)
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from engine import proposals as P
from engine.packs import PackError, PackManager

from .event_routes import get_packs

router = APIRouter(prefix="/api/proposals")


def get_store(request: Request) -> P.ProposalStore:
    return getattr(request.app.state, "proposals", None) or P.ProposalStore()


def _template(store: P.ProposalStore, template_id: str) -> dict:
    try:
        return store.template(template_id)
    except KeyError as e:
        raise HTTPException(404, str(e)) from None


class LocalizeReq(BaseModel):
    templateId: str
    locale: str


class EditReq(BaseModel):
    key: str
    text: str


class LabelReq(BaseModel):
    dictionary: str
    id: str
    text: str


class RenderReq(BaseModel):
    templateId: str
    locale: str
    customerId: str | None = None
    customer: dict[str, Any] | None = None


@router.get("/templates")
def templates(store: P.ProposalStore = Depends(get_store)) -> list[dict]:
    return [{**t, "sourceVersion": P.source_version(t)} for t in store.templates().values()]


@router.get("/customers")
def customers(store: P.ProposalStore = Depends(get_store)) -> list[dict]:
    return list(store.customers().values())


@router.post("/import/{kind}")
def import_json(kind: str, body: dict[str, Any], store: P.ProposalStore = Depends(get_store)) -> dict:
    if kind not in ("templates", "customers"):
        raise HTTPException(404, "kind is templates or customers")
    try:
        return {"id": store.import_json(kind, body)}
    except P.ProposalError as e:
        raise HTTPException(400, str(e)) from None


@router.post("/localize")
def localize(req: LocalizeReq, request: Request, store: P.ProposalStore = Depends(get_store),
             packs: PackManager = Depends(get_packs)) -> dict:
    t = _template(store, req.templateId)
    backend = request.app.state.engine.backend
    if backend is None:
        raise HTTPException(503, "The translation models are not installed")
    try:
        return P.localize(t, req.locale, store, backend=backend, packs=packs)
    except PackError as e:
        raise HTTPException(409, str(e)) from None


@router.get("/variant/{template_id}/{locale}")
def get_variant(template_id: str, locale: str, store: P.ProposalStore = Depends(get_store)) -> dict:
    t = _template(store, template_id)
    v = store.variant(template_id, locale, P.source_version(t))
    if v is None:
        raise HTTPException(404, f"No {locale} variant of {template_id} yet")
    return v


@router.put("/variant/{template_id}/{locale}")
def edit_variant(template_id: str, locale: str, req: EditReq, store: P.ProposalStore = Depends(get_store)) -> dict:
    t = _template(store, template_id)
    try:
        return P.approve_string(store, t, locale, req.key, req.text)
    except KeyError as e:
        raise HTTPException(404, str(e)) from None
    except P.ProposalError as e:
        raise HTTPException(409, str(e)) from None


@router.post("/variant/import")
def import_variant(body: dict[str, Any], store: P.ProposalStore = Depends(get_store)) -> dict:
    try:
        return P.import_variant(store, body)
    except P.ProposalError as e:
        raise HTTPException(400, str(e)) from None


@router.get("/english-labels")
def english_labels(store: P.ProposalStore = Depends(get_store)) -> dict:
    return store.english_labels()


@router.get("/dictionary/{locale}")
def get_dictionary(locale: str, store: P.ProposalStore = Depends(get_store),
                   packs: PackManager = Depends(get_packs)) -> dict:
    return store.dictionary(locale, packs)


@router.put("/dictionary/{locale}")
def edit_label(locale: str, req: LabelReq, store: P.ProposalStore = Depends(get_store),
               packs: PackManager = Depends(get_packs)) -> dict:
    return P.approve_label(store, locale, req.dictionary, req.id, req.text, packs)


@router.post("/dictionary/import")
def import_dictionary(body: dict[str, Any], store: P.ProposalStore = Depends(get_store)) -> dict:
    try:
        return P.import_dictionary(store, body)
    except P.ProposalError as e:
        raise HTTPException(400, str(e)) from None


@router.post("/render")
def render(req: RenderReq, store: P.ProposalStore = Depends(get_store),
           packs: PackManager = Depends(get_packs)) -> dict:
    t = _template(store, req.templateId)
    if req.customer is not None:
        customer = req.customer
    else:
        try:
            customer = store.customer(req.customerId or "")
        except KeyError as e:
            raise HTTPException(404, str(e)) from None
    variant = None if req.locale == "en" else store.variant(req.templateId, req.locale, P.source_version(t))
    try:
        return P.render(t, customer, req.locale, variant, store.dictionary(req.locale, packs), store.english_labels())
    except P.ProposalError as e:
        raise HTTPException(409, str(e)) from None
