"""API FastAPI : authentification, autorisations, questions, photos, historique, approbation de tickets."""
from __future__ import annotations

import hmac
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from ..audit import audit
from ..mcp_client.client import make_fleet_client
from ..mcp_server.service import FleetError
from ..retrieval.retriever import allowed
from ..schemas import StructuredAnswer, User
from .runtime import Runtime, build_runtime


class AskIn(BaseModel):
    question: str = Field(max_length=4000)


class ApproveIn(BaseModel):
    pending_id: str = Field(max_length=64)
    content_hash: str = Field(max_length=128)


class CancelIn(BaseModel):
    pending_id: str = Field(max_length=64)


def create_app(runtime: Runtime | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if getattr(app.state, "rt", None) is None:
            app.state.rt = build_runtime()
        yield

    app = FastAPI(title="PneuDoc API", version="1.0", lifespan=lifespan)
    app.state.rt = runtime

    def rt_of(request: Request) -> Runtime:
        return request.app.state.rt

    def current_user(request: Request, authorization: str | None = Header(default=None), x_bot_key: str | None = Header(default=None),
                     x_telegram_id: str | None = Header(default=None)) -> User:
        rt = rt_of(request)
        user = None
        if authorization and authorization.lower().startswith("bearer "):
            user = rt.directory.by_token(authorization[7:].strip())
        elif x_bot_key and x_telegram_id:
            if hmac.compare_digest(x_bot_key, rt.settings.bot_service_key):
                user = rt.directory.by_telegram_id(x_telegram_id)  # identité applicative associée au compte Telegram
        if user is None:
            raise HTTPException(401, "Authentification requise ou invalide.")
        if not rt.limiter.check(user.user_id) or not rt.limiter.charge_model_calls(user.user_id, 2):
            audit(rt.settings, "rate_limited", user.user_id)
            raise HTTPException(429, "Trop de requêtes ou quota quotidien atteint.")
        return user

    @app.get("/health")
    def health(request: Request):
        rt = rt_of(request)
        return {"status": "ok", "documents": rt.parts["meta"].count_documents(), "elements": rt.parts["meta"].count_elements(),
                "versions": rt.agent.deps.versions}

    @app.post("/ask", response_model=StructuredAnswer)
    def ask(body: AskIn, request: Request, user: User = Depends(current_user)):
        return rt_of(request).agent.run(user, body.question, None)

    @app.post("/analyze", response_model=StructuredAnswer)
    async def analyze(request: Request, file: UploadFile = File(...), question: str = Form(default=""), user: User = Depends(current_user)):
        rt = rt_of(request)
        data = await file.read(rt.settings.max_image_bytes + 1)
        if len(data) > rt.settings.max_image_bytes:
            raise HTTPException(413, "Image trop volumineuse.")
        return rt.agent.run(user, question[: rt.settings.max_question_chars + 1], data)

    def _fleet(request: Request, user: User):
        rt = rt_of(request)
        return make_fleet_client(rt.settings, rt.fleet, rt.directory.token_of(user.user_id))

    def _fleet_call(fn, *a):
        try:
            return fn(*a)
        except FleetError as e:
            code = {"forbidden": 403, "unauthenticated": 401, "not_found": 404, "invalid_equipment": 422}.get(e.code, 400)
            raise HTTPException(code, f"{e.code}")

    @app.get("/history/{equipment_id}")
    def history(equipment_id: str, request: Request, user: User = Depends(current_user)):
        return _fleet_call(_fleet(request, user).get_equipment_history, equipment_id)

    @app.get("/tickets/{equipment_id}")
    def tickets(equipment_id: str, request: Request, user: User = Depends(current_user)):
        return _fleet_call(_fleet(request, user).get_open_tickets, equipment_id)

    @app.post("/tickets/approve", response_model=StructuredAnswer)
    def approve(body: ApproveIn, request: Request, user: User = Depends(current_user)):
        return rt_of(request).agent.approve(user, body.pending_id, body.content_hash)

    @app.post("/tickets/cancel")
    def cancel(body: CancelIn, request: Request, user: User = Depends(current_user)):
        return rt_of(request).agent.cancel(user, body.pending_id)

    @app.get("/documents/{document_id}")
    def document(document_id: str, request: Request, user: User = Depends(current_user)):
        rt = rt_of(request)
        meta = rt.parts["meta"].get_document(document_id)
        # 404 (et non 403) : on ne révèle pas l'existence d'un document non autorisé
        if not meta or not (set(meta["allowed_groups"]) & set(user.groups)):
            raise HTTPException(404, "Document introuvable.")
        return Response(rt.parts["files"].get(meta["file_key"]), media_type="application/pdf")

    @app.get("/figures/{element_id:path}")
    def figure(element_id: str, request: Request, user: User = Depends(current_user)):
        rt = rt_of(request)
        el = rt.parts["meta"].get_element(element_id)
        if not el or el.kind != "figure" or not el.image_key or not allowed(el, user.groups):
            raise HTTPException(404, "Figure introuvable.")
        return Response(rt.parts["files"].get(el.image_key), media_type="image/png")

    return app


app = create_app()
