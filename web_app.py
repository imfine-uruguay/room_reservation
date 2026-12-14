import secrets
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock
from typing import Any

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from langchain_core.messages import HumanMessage
from langgraph.errors import GraphRecursionError
from openai import APIError
from pydantic import BaseModel, Field
from sqlalchemy.exc import SQLAlchemyError

from auth.application.auth_service import AuthService
from auth.domain.entities import User
from auth.domain.exceptions import InvalidCredentialsError
from auth.infrastructure.static_auth_repository import StaticAuthRepository
from calling_agent.application.agent.graph_builder import build_agent_for_user
from calling_agent.application.agent.responses import (
    extract_agent_reply,
    format_conversation_history,
)
from core.logging.logger import setup_logger
from utils.database.init_db import init_db

logger = setup_logger(__name__)
_SESSION_COOKIE = "room_assistant_session"
_SESSION_TTL_SECONDS = 8 * 60 * 60
_WEB_DIRECTORY = Path(__file__).parent / "web"
_ICON_DIRECTORY = Path(__file__).parent / "resources" / "icons"
_INDEX_FILE = _WEB_DIRECTORY / "index.html"
_auth_service = AuthService(StaticAuthRepository())


@dataclass
class ChatSession:
    user: User
    agent: Any
    thread_id: str
    expires_at: float
    lock: Lock = field(default_factory=Lock)


_sessions: dict[str, ChatSession] = {}


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=1, max_length=256)
    privacy_consent: bool = False


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="DHARMA Production Schedule", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=_WEB_DIRECTORY), name="static")
app.mount("/icons", StaticFiles(directory=_ICON_DIRECTORY), name="icons")


def _require_session(request: Request) -> tuple[str, ChatSession]:
    token = request.cookies.get(_SESSION_COOKIE)
    session = _sessions.get(token or "")
    if session is None or session.expires_at <= time.monotonic():
        if token:
            _sessions.pop(token, None)
        raise HTTPException(status_code=401, detail="Please sign in to continue.")
    return token, session


@app.get("/", response_class=HTMLResponse)
def home() -> HTMLResponse:
    return HTMLResponse(_INDEX_FILE.read_text(encoding="utf-8"))


@app.get("/api/session")
def get_session(request: Request) -> dict[str, str]:
    _, session = _require_session(request)
    return {"display_name": session.user.display_name}


@app.get("/api/history")
def get_history(request: Request) -> dict[str, list[dict[str, str]]]:
    _, session = _require_session(request)
    config = {"configurable": {"thread_id": session.thread_id}}
    with session.lock:
        state = session.agent.get_state(config)

    messages = (getattr(state, "values", None) or {}).get("messages", [])
    return {"messages": format_conversation_history(messages or [])}


@app.post("/api/login")
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
) -> dict[str, str]:
    if not payload.privacy_consent:
        raise HTTPException(
            status_code=400,
            detail="Debes aceptar el acuerdo de confidencialidad para continuar.",
        )
    try:
        user = _auth_service.login(payload.username.strip(), payload.password.strip())
    except InvalidCredentialsError:
        raise HTTPException(status_code=401, detail="Incorrect username or password.") from None

    token = secrets.token_urlsafe(32)
    _sessions[token] = ChatSession(
        user=user,
        agent=build_agent_for_user(user, privacy_consent=True),
        thread_id=secrets.token_urlsafe(16),
        expires_at=time.monotonic() + _SESSION_TTL_SECONDS,
    )
    response.set_cookie(
        key=_SESSION_COOKIE,
        value=token,
        max_age=_SESSION_TTL_SECONDS,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="strict",
        path="/",
    )
    return {"display_name": user.display_name}


@app.post("/api/logout")
def logout(request: Request, response: Response) -> dict[str, str]:
    token = request.cookies.get(_SESSION_COOKIE)
    if token:
        _sessions.pop(token, None)
    response.delete_cookie(
        key=_SESSION_COOKIE,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="strict",
        path="/",
    )
    return {"status": "signed out"}


@app.post("/api/conversation/new")
def new_conversation(request: Request) -> dict[str, str]:
    _, session = _require_session(request)
    with session.lock:
        session.thread_id = secrets.token_urlsafe(16)
    return {"status": "new conversation"}


@app.post("/api/chat")
def chat(payload: ChatRequest, request: Request) -> dict[str, str]:
    _, session = _require_session(request)
    message = payload.message.strip()
    if not message:
        raise HTTPException(status_code=422, detail="Message cannot be blank.")

    config = {"configurable": {"thread_id": session.thread_id}}
    try:
        with session.lock:
            result = session.agent.invoke(
                {"messages": [HumanMessage(content=message)]},
                config=config,
            )
    except (APIError, SQLAlchemyError, GraphRecursionError):
        logger.exception("Agent request failed for authenticated user")
        raise HTTPException(
            status_code=502,
            detail="The assistant couldn't complete that request. Please try again.",
        ) from None

    reply = extract_agent_reply(result.get("messages", []) or [])
    if reply is None:
        logger.error("Agent returned no user-facing response")
        raise HTTPException(
            status_code=502,
            detail="I couldn't prepare a reply this time. Please try again.",
        )
    return {"reply": reply}
