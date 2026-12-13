"""LinguaGrid web server: the JSON API under /api and the built React UI (web/dist) at /.

The server only translates HTTP into calls to engine/ - there is no translation logic here. Every endpoint is the
one listed in CLAUDE.md "API". OpenAPI docs: /docs. Nothing here talks to the internet (offline: true).

Startup (create_app's lifespan) does four things and nothing else:
  1. load the IndicTrans2 models lazily (see evidence/hardware_profile.md) - or use the backend a test passes in;
  2. open the translation memory in data/linguagrid.db and add data/seed_tm.csv rows that are not there yet
     (insert-only: a correction made in the UI is never overwritten by the seed file);
  3. open the bundle store and the template store (the three sample templates are added if missing);
  4. read the glossary (data/glossary.csv).
Nothing is translated at startup: localized app bundles and templates are served from SQLite as they were saved.
/api/health shows model_calls, so you can see that for yourself.

Threads: every endpoint that may call the model is a plain `def`, so FastAPI runs it in its thread pool and the
server stays responsive; the backend itself translates one batch at a time (a lock in backends/indictrans2_ct2.py).
Document jobs run as background tasks and are kept in memory (they are lost when the server stops).
"""
from __future__ import annotations

import base64
import binascii
import re
import threading
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from server import event_routes  # noqa: E402  (Challenge 1 routes: /api/v2/translate, /api/packs, /api/model)
from server import proposal_routes  # noqa: E402  (Challenge 1 Phase 1: /api/proposals/...)
from fastapi import APIRouter, BackgroundTasks, Depends, FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from engine import glossary as glossary_mod
from engine import langs, pipeline
from engine.bundles import BundleStore, remember_human
from engine.formats import chat, docx as docx_fmt, html_md, i18n_json, text as text_fmt
from engine.paths import data_file
from engine.templates import NotLocalizedError, TemplateNotFoundError, TemplateStore, seed_samples
from engine.tm import DEFAULT_DB, TranslationMemory

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "web" / "dist"
SWAGGER = Path(__file__).resolve().parent / "static" / "swagger"  # Swagger UI 5.36.0, served locally

Lang = Literal["en", "hi", "ml", "ta", "ar", "sw"]
SourceLang = Literal["auto", "en", "hi", "ml", "ta", "ar", "sw"]
Mode = Literal["full", "no_glossary", "raw"]

# Browsers on this laptop and on the local network (phone on the S24 hotspot, Vite dev server, Expo web) may call
# the API from another origin. Private address ranges only: localhost, 10.x, 172.16-31.x, 192.168.x, any port.
LOCAL_ORIGINS = (r"https?://(localhost|127\.0\.0\.1|\[::1\]|10\.\d{1,3}\.\d{1,3}\.\d{1,3}"
                 r"|192\.168\.\d{1,3}\.\d{1,3}|172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(:\d+)?")

DOCUMENT_KINDS = {".docx": "docx", ".html": "html", ".htm": "html", ".md": "markdown", ".markdown": "markdown"}
MEDIA_TYPES = {"docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
               "html": "text/html; charset=utf-8", "markdown": "text/markdown; charset=utf-8"}
MAX_UPLOAD_BYTES = 20 * 1024 * 1024
MAX_JOBS = 50  # finished document jobs kept in memory; the oldest are forgotten


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---- what the server holds while it runs -----------------------------------------------------------------------
@dataclass
class Engine:
    """The engine objects every request uses (one set per app; tests make their own on a temporary database)."""
    backend: Any                    # IndicTrans2Backend, or a fake in tests; None if the model files are missing
    tm: TranslationMemory
    bundles: BundleStore
    templates: TemplateStore
    jobs: dict[str, dict] = field(default_factory=dict)      # document jobs: status + results
    files: dict[tuple[str, str], bytes] = field(default_factory=dict)  # (job_id, lang) -> translated file
    jobs_lock: threading.Lock = field(default_factory=threading.Lock)


def get_engine(request: Request) -> Engine:
    return request.app.state.engine


def model_engine(request: Request) -> Engine:
    """Like get_engine, for endpoints that need the model: 503 if it could not be loaded."""
    eng = get_engine(request)
    if eng.backend is None:
        raise HTTPException(503, "The translation model is not loaded (run scripts/setup_models.py while online)")
    return eng


def _kw(eng: Engine) -> dict:
    """The engine objects to pass to every adapter, so nothing falls back to another database."""
    return {"backend": eng.backend, "tm": eng.tm}


def segments_out(segments: list[dict]) -> list[dict]:
    """Pipeline segments use "text" for the translation; the API calls it "target" (CLAUDE.md). Other fields
    (needs_review, rung, protected_tokens, memory_origin) are kept: the UI colours and highlights with them."""
    return [{"target" if k == "text" else k: v for k, v in s.items()} for s in segments]


# ---- request bodies ----------------------------------------------------------------------------------------------
class TranslateRequest(BaseModel):
    text: str = Field(max_length=50_000)
    source: SourceLang = "auto"
    targets: list[Lang] = Field(min_length=1)
    mode: Mode = "full"
    confidence: bool = False


class LocalizeJsonRequest(BaseModel):
    data: dict
    source: Lang = "en"
    targets: list[Lang] = Field(min_length=1)
    bundle_name: str = "field_app"
    existing_targets: dict[Lang, dict] | None = None


class BundleEdit(BaseModel):
    key: str
    value: str


class ChatRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    message: str = Field(max_length=10_000)
    from_: SourceLang = Field("auto", alias="from")
    to: Lang = "en"


class TemplateCreate(BaseModel):
    name: str = Field(min_length=1)
    kind: Literal["markdown", "html", "form", "docx"]
    body: str = Field(description="the text; for kind=docx the .docx file as base64")
    src: Lang = "en"
    variables: list[dict] | dict[str, str] | None = None
    currency: str = "INR"
    sample_values: dict | None = None


class TemplateUpdate(BaseModel):
    name: str | None = None
    kind: Literal["markdown", "html", "form", "docx"] | None = None
    body: str | None = None
    src: Lang | None = None
    variables: list[dict] | dict[str, str] | None = None
    currency: str | None = None
    sample_values: dict | None = None


class LocalizeTemplate(BaseModel):
    targets: list[Lang] | None = None  # default: every language except the template's own


class RenderRequest(BaseModel):
    lang: Lang
    values: dict | None = None  # None = the template's example values
    arabic_digits: bool = False


class GlossaryRule(BaseModel):
    rule: Literal["dnt", "rewrite", "replace"]
    source_term: str = Field(min_length=1)
    replacement: str = ""
    languages: str = "all"
    match: Literal["word", "word_cs", "regex"] = "word"
    condition: str = ""
    note: str = ""


class TmEdit(BaseModel):
    src: Lang
    tgt: Lang
    source_text: str = Field(min_length=1)
    target_text: str = Field(min_length=1)


# ---- the API -----------------------------------------------------------------------------------------------------
api = APIRouter(prefix="/api")


@api.get("/health")
def health(eng: Engine = Depends(get_engine)) -> dict:
    """Is the server up, is the model loaded, which glossary is live. model_calls counts translate_batch calls
    since startup (the warm-up is not counted): 0 after serving saved bundles or rendering a template."""
    backend = eng.backend
    return {
        "model_loaded": backend is not None,
        "engine": getattr(backend, "name", None),
        "languages": langs.CODES,
        "language_info": [{"code": l.code, "name": l.name, "native": l.native, "rtl": l.rtl}
                          for l in langs.LANGUAGES.values()],
        "glossary_version": glossary_mod.get_glossary().version,
        "model_calls": getattr(backend, "calls", None),
        "model_sentences": getattr(backend, "sentences", None),
        "offline": True,
    }


# -- Translate tab --
@api.post("/translate")
def translate(req: TranslateRequest, eng: Engine = Depends(model_engine)) -> dict:
    """Plain text into each target. mode=raw is the bare model, no_glossary skips glossary + memory, full is
    LinguaGrid. Text is split into sentences; segments[] has one entry per sentence."""
    out = text_fmt.localize_text(req.text, req.source, list(req.targets), req.mode, confidence=req.confidence,
                                 **_kw(eng))
    return {"source": out["source"], "mode": req.mode,
            "targets": {lang: {"text": r["text"], "segments": segments_out(r["segments"]), "summary": r["summary"]}
                        for lang, r in out["targets"].items()}}


# -- App UI strings tab --
@api.post("/localize/json")
def localize_json(req: LocalizeJsonRequest, eng: Engine = Depends(model_engine)) -> dict:
    """An i18next / React Native bundle into each target; only new or changed keys go to the model (incremental
    sync). The result is saved as the latest bundle for (bundle_name, lang)."""
    out = i18n_json.localize_json(req.data, req.source, list(req.targets), bundle_name=req.bundle_name,
                                  existing_targets=req.existing_targets, store=eng.bundles, **_kw(eng))
    return {"bundle_name": req.bundle_name, "source": req.source,
            "targets": {lang: {**{k: v for k, v in r.items() if k != "segments"},
                               "segments": {key: segments_out(segs) for key, segs in r["segments"].items()}}
                        for lang, r in out.items()}}


@api.get("/bundles")
def list_bundles(eng: Engine = Depends(get_engine)) -> list[dict]:
    return eng.bundles.list()


@api.get("/bundles/{lang}")
def get_bundle(lang: Lang, name: str = "field_app", eng: Engine = Depends(get_engine)) -> dict:
    """The saved bundle JSON (straight from SQLite, no model call) - the phone view and the Expo app use this."""
    bundle = eng.bundles.get(name, lang)
    if bundle is None:
        raise HTTPException(404, f"no bundle {name!r} for {lang!r} yet: POST /api/localize/json first")
    return bundle.data


@api.put("/bundles/{lang}")
def edit_bundle(lang: Lang, edit: BundleEdit, name: str = "field_app", eng: Engine = Depends(get_engine)) -> dict:
    """A person corrects one string: the stored bundle changes and a human TM entry is written."""
    try:
        bundle = eng.bundles.edit_key(name, lang, edit.key, edit.value, tm=eng.tm)
    except KeyError as e:
        raise HTTPException(404, f"no string {edit.key!r} in bundle {name!r} for {lang!r}") from e
    return {"bundle_name": name, "lang": lang, "key": edit.key, "value": edit.value, "json": bundle.data,
            "updated_at": bundle.updated_at}


# -- Chat tab --
@api.post("/chat/translate")
def chat_translate(req: ChatRequest, eng: Engine = Depends(model_engine)) -> dict:
    """One chat message. from="auto" detects the language (script first, then Swahili/English word lists)."""
    out = chat.translate_message(req.message, req.from_, req.to, **_kw(eng))
    return {**out, "segments": segments_out(out["segments"])}


# -- Documents tab --
def _plain_text(kind: str, content: bytes) -> list[str]:
    """The readable text of a document, for language detection and the before/after preview."""
    if kind == "docx":
        return docx_fmt.paragraph_texts(content)
    text = content.decode("utf-8-sig")
    if kind == "html":
        from bs4 import BeautifulSoup
        return [line for line in BeautifulSoup(text, "html.parser").get_text("\n").splitlines() if line.strip()]
    return text.splitlines()


def _run_document_job(eng: Engine, job_id: str, kind: str, content: bytes, source: str, targets: list[str]) -> None:
    """Translate one uploaded file into each target, one language at a time so the status shows progress."""
    job = eng.jobs[job_id]
    job["status"] = "running"
    try:
        src = text_fmt.resolve_source("\n".join(_plain_text(kind, content))[:2000], source)
        job["source"] = src
        for lang in targets:
            job["results"][lang]["status"] = "running"
            if kind == "docx":
                r = docx_fmt.localize_docx(content, src, [lang], **_kw(eng))[lang]
                data = r["docx"]
            elif kind == "html":
                r = html_md.localize_html(content.decode("utf-8-sig"), src, [lang], **_kw(eng))[lang]
                data = r["html"].encode("utf-8")
            else:
                r = html_md.localize_markdown(content.decode("utf-8-sig"), src, [lang], **_kw(eng))[lang]
                data = r["markdown"].encode("utf-8")
            eng.files[(job_id, lang)] = data
            job["results"][lang].update(status="done", summary=r["summary"], preview=_plain_text(kind, data),
                                        download_url=f"/api/documents/{job_id}/{lang}")
        job["status"] = "done"
    except Exception as e:  # the job reports the error; the server keeps running
        job.update(status="error", error=f"{type(e).__name__}: {e}")
    job["finished_at"] = _now()


@api.post("/documents")
def upload_document(background: BackgroundTasks, file: UploadFile = File(...),
                    targets: list[str] = Form(..., description="language codes: repeat the field or 'ml,ar'"),
                    source: str = Form("en"), eng: Engine = Depends(model_engine)) -> dict:
    """Upload a DOCX, HTML or Markdown file; it is translated in the background. Poll GET /api/documents/{job_id}."""
    codes = [c.strip() for t in targets for c in t.split(",") if c.strip()]
    for code in codes + ([] if source == "auto" else [source]):
        langs.get(code)  # 400 for an unknown code
    if not codes:
        raise HTTPException(400, "targets is empty")
    filename = file.filename or "document"
    kind = DOCUMENT_KINDS.get(Path(filename).suffix.lower())
    if kind is None:
        raise HTTPException(400, f"unsupported file type {Path(filename).suffix!r}: use .docx, .html or .md")
    content = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "file larger than 20 MB")
    try:
        source_preview = _plain_text(kind, content)
    except Exception as e:
        raise HTTPException(400, f"cannot read {filename}: {type(e).__name__}: {e}") from e

    job_id = uuid.uuid4().hex[:12]
    with eng.jobs_lock:
        while len(eng.jobs) >= MAX_JOBS:  # forget the oldest job and its files
            old = next(iter(eng.jobs))
            eng.jobs.pop(old)
            for key in [k for k in eng.files if k[0] == old]:
                eng.files.pop(key)
        eng.jobs[job_id] = {"job_id": job_id, "filename": filename, "kind": kind, "source": source,
                            "targets": codes, "status": "queued", "error": None, "created_at": _now(),
                            "finished_at": None, "source_preview": source_preview,
                            "results": {c: {"status": "queued", "summary": None, "preview": None,
                                            "download_url": None} for c in codes}}
    background.add_task(_run_document_job, eng, job_id, kind, content, source, codes)
    return {"job_id": job_id}


@api.get("/documents/{job_id}")
def document_status(job_id: str, eng: Engine = Depends(get_engine)) -> dict:
    """status: queued | running | done | error; each target has its own status, summary, preview, download_url."""
    job = eng.jobs.get(job_id)
    if job is None:
        raise HTTPException(404, f"no document job {job_id!r} (jobs are kept in memory until the server stops)")
    return job


@api.get("/documents/{job_id}/{lang}")
def document_download(job_id: str, lang: Lang, eng: Engine = Depends(get_engine)) -> Response:
    """The translated file (the download_url of a finished target)."""
    job, data = eng.jobs.get(job_id), eng.files.get((job_id, lang))
    if job is None or data is None:
        raise HTTPException(404, f"no translated {lang!r} file for job {job_id!r}")
    path = Path(job["filename"])
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", path.stem) or "document"
    return Response(data, media_type=MEDIA_TYPES[job["kind"]],
                    headers={"Content-Disposition": f'attachment; filename="{stem}.{lang}{path.suffix.lower()}"'})


# -- Templates tab --
def _template_out(eng: Engine, template_id: int, with_versions: bool = False) -> dict:
    t = eng.templates.get(template_id)
    out = t.to_dict()
    if with_versions:  # the stored translations, so the phone view can cache them (no model call)
        out["versions"] = {}
        for lang in t.localized:
            v = eng.templates.version(template_id, lang)
            if t.kind == "docx":
                v["body"] = base64.b64encode(v["body"]).decode("ascii")
            out["versions"][lang] = v
    return out


def _body(kind: str, body: str) -> str | bytes:
    """A docx body arrives as base64 text; everything else is text."""
    if kind != "docx":
        return body
    try:
        return base64.b64decode(body, validate=True)
    except binascii.Error as e:
        raise HTTPException(400, "a docx template body must be the .docx file as base64") from e


@api.get("/templates")
def list_templates(eng: Engine = Depends(get_engine)) -> list[dict]:
    return [t.to_dict() for t in eng.templates.list()]


@api.get("/templates/{template_id}")
def get_template(template_id: int, eng: Engine = Depends(get_engine)) -> dict:
    """The template and every stored translation ("versions")."""
    return _template_out(eng, template_id, with_versions=True)


@api.post("/templates", status_code=201)
def create_template(req: TemplateCreate, eng: Engine = Depends(get_engine)) -> dict:
    t = eng.templates.create(req.name, req.kind, _body(req.kind, req.body), src=req.src, variables=req.variables,
                             currency=req.currency, sample_values=req.sample_values)
    return t.to_dict()


@api.put("/templates/{template_id}")
def update_template(template_id: int, req: TemplateUpdate, eng: Engine = Depends(get_engine)) -> dict:
    """Change any field. A new body, kind or source language deletes the stored translations."""
    changes = req.model_dump(exclude_unset=True)
    if "body" in changes:
        changes["body"] = _body(changes.get("kind") or eng.templates.get(template_id).kind, changes["body"])
    return eng.templates.update(template_id, **changes).to_dict()


@api.delete("/templates/{template_id}")
def delete_template(template_id: int, eng: Engine = Depends(get_engine)) -> dict:
    eng.templates.delete(template_id)
    return {"deleted": template_id}


@api.post("/templates/{template_id}/localize")
def localize_template(template_id: int, req: LocalizeTemplate | None = None,
                      eng: Engine = Depends(model_engine)) -> dict:
    """Translate the template ONCE per language and store each version ("Localize")."""
    targets = list(req.targets) if req and req.targets else None
    out = eng.templates.localize(template_id, targets, **_kw(eng))
    return {"template": _template_out(eng, template_id),
            "targets": {lang: {**r, "segments": segments_out(r["segments"])} for lang, r in out.items()}}


@api.post("/templates/{template_id}/render")
def render_template(template_id: int, req: RenderRequest, eng: Engine = Depends(get_engine)) -> dict:
    """Fill a stored translation with locale-formatted values ("Fill"). No model call. 409 if the language was
    never localized. A docx body comes back as base64 (body_encoding says which)."""
    out = eng.templates.render(template_id, req.lang, req.values, arabic_digits=req.arabic_digits)
    if isinstance(out["body"], (bytes, bytearray)):
        return {**out, "body": base64.b64encode(out["body"]).decode("ascii"), "body_encoding": "base64"}
    return {**out, "body_encoding": "text"}


# -- Glossary & Memory tab --
def _glossary_out() -> dict:
    return {"version": glossary_mod.get_glossary().version,
            "rules": [{"id": i, **row} for i, row in enumerate(glossary_mod.read_rows())]}


@api.get("/glossary")
def list_glossary() -> dict:
    """Every rule of data/glossary.csv with its id (= its row number) and the current glossary_version."""
    return _glossary_out()


@api.post("/glossary", status_code=201)
def add_glossary_rule(rule: GlossaryRule) -> dict:
    glossary_mod.add_rule(rule.model_dump())
    return _glossary_out()


@api.put("/glossary/{rule_id}")
def update_glossary_rule(rule_id: int, rule: GlossaryRule) -> dict:
    try:
        glossary_mod.update_rule(rule_id, rule.model_dump())
    except IndexError as e:
        raise HTTPException(404, f"no glossary rule {rule_id}") from e
    return _glossary_out()


@api.delete("/glossary/{rule_id}")
def delete_glossary_rule(rule_id: int) -> dict:
    try:
        glossary_mod.delete_rule(rule_id)
    except IndexError as e:
        raise HTTPException(404, f"no glossary rule {rule_id}") from e
    return _glossary_out()


@api.get("/tm")
def search_tm(q: str = "", src: Lang | None = None, tgt: Lang | None = None,
              limit: int = Query(200, ge=1, le=2000), eng: Engine = Depends(get_engine)) -> dict:
    """Browse the translation memory, newest first. origin: human (seed file, edits) or machine."""
    return {"entries": eng.tm.search(q, src, tgt, limit), "total": eng.tm.count()}


@api.put("/tm")
def put_tm(edit: TmEdit, eng: Engine = Depends(get_engine)) -> dict:
    """Store a person's translation. Besides the exact entry, each sentence with protected tokens also becomes a
    human pattern ("Generated [0] today."), so the correction applies when only a number or name changes."""
    if edit.src == edit.tgt:
        raise HTTPException(400, "src and tgt must differ")
    return remember_human(eng.tm, edit.src, edit.tgt, edit.source_text, edit.target_text)


# ---- the app -----------------------------------------------------------------------------------------------------
# Files that must never come from a stale browser cache: the page itself, the service worker and the manifest.
# After `npm run build` the browser then always sees the new service worker, which swaps in the new build.
ALWAYS_REVALIDATE = {"index.html", "sw.js", "manifest.webmanifest"}


def _cache_headers(file: Path) -> dict[str, str]:
    """no-cache for the page / service worker / manifest; hashed files in assets/ never change, so cache forever."""
    if file.name in ALWAYS_REVALIDATE or file.name.startswith("workbox-"):
        return {"Cache-Control": "no-cache"}
    if file.parent.name == "assets":
        return {"Cache-Control": "public, max-age=31536000, immutable"}
    return {}


def _media_type(file: Path) -> str | None:
    """Content types Windows' registry may not know (None = let Starlette guess from the extension)."""
    return {".webmanifest": "application/manifest+json", ".js": "text/javascript", ".woff2": "font/woff2"}.get(
        file.suffix)


def _load_backend():
    """The shared IndicTrans2 backend (models load lazily); None if it cannot be created."""
    try:
        return pipeline.get_backend()
    except FileNotFoundError:
        return None


def create_app(backend=None, db_path: Path | str = DEFAULT_DB, seed_csv: Path | None = None, packs=None,
               proposals=None) -> FastAPI:
    """Build the app. Tests pass a fake backend and a temporary database; app_desktop.py and dev_server.bat use the defaults
    (the IndicTrans2 models, data/linguagrid.db, data/seed_tm.csv)."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        tm = TranslationMemory(db_path)
        tm.import_csv(seed_csv or data_file("seed_tm.csv"))  # insert-only
        templates = TemplateStore(db_path)
        seed_samples(templates)  # insert-only
        glossary_mod.get_glossary()
        app.state.engine = Engine(backend=backend if backend is not None else _load_backend(), tm=tm,
                                  bundles=BundleStore(db_path), templates=templates)
        app.state.packs = packs  # None = the shared PackManager (engine/packs.py); tests pass their own
        app.state.proposals = proposals  # None = data/proposals (engine/proposals.py); tests pass their own
        yield

    # FastAPI 0.165 has built-in OpenTelemetry hooks. Only the no-op opentelemetry-api package is installed (no SDK,
    # no exporter), so nothing could be sent anyway; switching it off explicitly means an environment variable such
    # as FASTAPI_OTEL_AUTO_CONFIGURE=true can never make the server try to export over the network.
    # docs_url/redoc_url=None: FastAPI's own /docs and /redoc pages load their JS, CSS and fonts from CDNs, which
    # fails with the network cable pulled. /docs below uses the copy in server/static/swagger instead.
    app = FastAPI(title="LinguaGrid", version="0.5.0", lifespan=lifespan, docs_url=None, redoc_url=None,
                  telemetry={"auto_configure": False, "tracing": False, "metrics": False, "logs": False,
                             "operation_spans": False},
                  description="Offline translation & localization engine: English <-> Malayalam, Hindi, Tamil. "
                              "IndicTrans2 200M (MIT) on the CPU; no internet, no API keys.")
    app.add_middleware(CORSMiddleware, allow_origin_regex=LOCAL_ORIGINS, allow_credentials=False,
                       allow_methods=["*"], allow_headers=["*"])

    @app.exception_handler(NotLocalizedError)
    async def not_localized(_: Request, e: NotLocalizedError) -> JSONResponse:
        return JSONResponse({"detail": str(e)}, status_code=409)

    @app.exception_handler(TemplateNotFoundError)
    async def template_not_found(_: Request, e: TemplateNotFoundError) -> JSONResponse:
        return JSONResponse({"detail": str(e)}, status_code=404)

    @app.exception_handler(ValueError)  # unsupported language, invalid glossary rule, bad template, ...
    async def bad_request(_: Request, e: ValueError) -> JSONResponse:
        return JSONResponse({"detail": str(e)}, status_code=400)

    app.include_router(api)
    app.include_router(event_routes.router)
    app.include_router(proposal_routes.router)
    app.mount("/static/swagger", StaticFiles(directory=SWAGGER), name="swagger")

    @app.get("/docs", include_in_schema=False)
    def docs() -> HTMLResponse:
        """Interactive API docs, fully offline: local Swagger UI files, no favicon, no online validator badge."""
        return get_swagger_ui_html(openapi_url=app.openapi_url, title="LinguaGrid API",
                                   swagger_js_url="/static/swagger/swagger-ui-bundle.js",
                                   swagger_css_url="/static/swagger/swagger-ui.css", swagger_favicon_url="data:,",
                                   swagger_ui_parameters={"validatorUrl": None})

    # Registered LAST: it matches every path, so any route added after it would never be reached.
    @app.get("/{path:path}", include_in_schema=False)
    def web_ui(path: str) -> FileResponse:
        """Serve a file from web/dist if it exists, otherwise index.html so React routes like /m work."""
        if path.startswith("api/") or path == "api":
            raise HTTPException(status_code=404, detail="Unknown API endpoint")
        if not (DIST / "index.html").exists():
            raise HTTPException(status_code=503, detail="Web UI not built yet: run `npm run build` in web/")
        candidate = (DIST / path).resolve()
        if not (path and candidate.is_file() and candidate.is_relative_to(DIST.resolve())):
            candidate = DIST / "index.html"
        return FileResponse(candidate, media_type=_media_type(candidate), headers=_cache_headers(candidate))

    return app


app = create_app()
