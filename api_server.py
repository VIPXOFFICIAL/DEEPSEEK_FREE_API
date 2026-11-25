# Developer / Owner / Creator: @VIP_X_OFFICIAL
# #VIP_X_OFFICIAL #DeepSeek4Free

#!/usr/bin/env python3
"""
DeepSeek4Free - OpenAI-compatible HTTP API
Port: 8001

Session Reuse: Reuses the same chat session for many requests to avoid
creating too many chats (reduces ban risk).
"""

import os
import time
import uuid
import json
import threading
from typing import List, Optional, Dict, Any, AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime, timedelta

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

# ---------- DeepSeek client ----------
from dsk.api import DeepSeekAPI, AuthenticationError, RateLimitError, NetworkError, APIError

AUTH_TOKEN = os.getenv("DEEPSEEK_AUTH_TOKEN")
if not AUTH_TOKEN:
    raise RuntimeError("DEEPSEEK_AUTH_TOKEN not set in .env")

api_client: Optional[DeepSeekAPI] = None

# ---------- Session Manager (reuses same chat) ----------
class SessionManager:
    def __init__(self):
        self.lock = threading.Lock()
        self.chat_id: Optional[str] = None
        self.created_at: Optional[datetime] = None
        self.request_count: int = 0
        # Config: how long / how many requests before creating new chat
        self.max_age_minutes = 45          # after 45 min force new chat
        self.max_requests_per_chat = 40    # after 40 requests force new chat

    def get_or_create(self, client: DeepSeekAPI) -> str:
        with self.lock:
            now = datetime.now()
            need_new = False

            if self.chat_id is None:
                need_new = True
            elif self.created_at and (now - self.created_at) > timedelta(minutes=self.max_age_minutes):
                need_new = True
                print(f"[Session] Chat too old ({self.max_age_minutes} min) → creating new")
            elif self.request_count >= self.max_requests_per_chat:
                need_new = True
                print(f"[Session] Reached {self.max_requests_per_chat} requests → creating new")

            if need_new:
                self.chat_id = client.create_chat_session()
                self.created_at = now
                self.request_count = 0
                print(f"[Session] New chat created: {self.chat_id}")

            self.request_count += 1
            print(f"[Session] Reusing chat {self.chat_id} (req #{self.request_count})")
            return self.chat_id

    def force_new(self, client: DeepSeekAPI) -> str:
        with self.lock:
            self.chat_id = client.create_chat_session()
            self.created_at = datetime.now()
            self.request_count = 1
            print(f"[Session] Forced new chat: {self.chat_id}")
            return self.chat_id

    def status(self) -> dict:
        with self.lock:
            age = None
            if self.created_at:
                age = int((datetime.now() - self.created_at).total_seconds())
            return {
                "chat_id": self.chat_id,
                "request_count": self.request_count,
                "age_seconds": age,
                "max_age_minutes": self.max_age_minutes,
                "max_requests_per_chat": self.max_requests_per_chat,
            }

session_mgr = SessionManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    global api_client
    # Reload token from .env in case it was updated
    load_dotenv(override=True)
    token = os.getenv("DEEPSEEK_AUTH_TOKEN")
    api_client = DeepSeekAPI(token)
    print("✅ DeepSeekAPI initialized")
    yield
    print("Shutting down...")


app = FastAPI(
    title="DeepSeek4Free API",
    description="OpenAI-compatible API powered by DeepSeek (via deepseek4free) with smart session reuse",
    version="1.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- Models ----------
class ChatMessage(BaseModel):
    role: str
    content: str


class ChatCompletionRequest(BaseModel):
    model: str = "deepseek-chat"
    messages: List[ChatMessage]
    stream: bool = False
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = None
    # Extra DeepSeek features
    thinking: bool = False
    search: bool = False
    # Force new chat for this request
    new_chat: bool = False


# ---------- Helpers ----------
def extract_prompt(messages: List[ChatMessage]) -> str:
    """Use only the last user message for continuation in same chat.
    This prevents the whole history from being resent every time.
    """
    # Prefer last user message (cleanest for session reuse)
    for m in reversed(messages):
        if m.role.lower() == "user":
            return m.content
    # Fallback
    return messages[-1].content if messages else ""


def make_openai_chunk(content: str, finish_reason: Optional[str] = None) -> str:
    chunk = {
        "id": f"chatcmpl-{uuid.uuid4().hex[:12]}",
        "object": "chat.completion.chunk",
        "created": int(time.time()),
        "model": "deepseek-chat",
        "choices": [
            {
                "index": 0,
                "delta": {"content": content} if content else {},
                "finish_reason": finish_reason,
            }
        ],
    }
    return f"data: {json.dumps(chunk)}\n\n"


def make_openai_response(content: str) -> Dict[str, Any]:
    return {
        "id": f"chatcmpl-{uuid.uuid4().hex[:12]}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": "deepseek-chat",
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
    }


# ---------- Endpoints ----------
@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "deepseek4free-api",
        "session": session_mgr.status(),
    }


@app.get("/v1/models")
async def list_models():
    return {
        "object": "list",
        "data": [
            {
                "id": "deepseek-chat",
                "object": "model",
                "created": 1700000000,
                "owned_by": "deepseek",
            },
            {
                "id": "deepseek-reasoner",
                "object": "model",
                "created": 1700000000,
                "owned_by": "deepseek",
            },
        ],
    }


@app.post("/v1/chat/completions")
async def chat_completions(req: ChatCompletionRequest):
    if not api_client:
        raise HTTPException(status_code=503, detail="API client not ready")

    if not req.messages:
        raise HTTPException(status_code=400, detail="messages cannot be empty")

    prompt = extract_prompt(req.messages)
    thinking_enabled = req.thinking or (req.model == "deepseek-reasoner")

    try:
        if req.new_chat:
            chat_id = session_mgr.force_new(api_client)
        else:
            chat_id = session_mgr.get_or_create(api_client)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to get/create session: {str(e)}")

    if req.stream:
        async def generate() -> AsyncGenerator[str, None]:
            try:
                for chunk in api_client.chat_completion(
                    chat_id,
                    prompt,
                    thinking_enabled=thinking_enabled,
                    search_enabled=req.search,
                ):
                    if chunk.get("type") == "text" and chunk.get("content"):
                        yield make_openai_chunk(chunk["content"])

                    if chunk.get("finish_reason") == "stop":
                        break

                yield make_openai_chunk("", finish_reason="stop")
                yield "data: [DONE]\n\n"
            except Exception as e:
                # If session died, force new one next time
                session_mgr.chat_id = None
                error_chunk = {
                    "error": {
                        "message": str(e),
                        "type": "server_error",
                    }
                }
                yield f"data: {json.dumps(error_chunk)}\n\n"
                yield "data: [DONE]\n\n"

        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    # Non-streaming
    try:
        full_text = []
        for chunk in api_client.chat_completion(
            chat_id,
            prompt,
            thinking_enabled=thinking_enabled,
            search_enabled=req.search,
        ):
            if chunk.get("type") == "text" and chunk.get("content"):
                full_text.append(chunk["content"])
            if chunk.get("finish_reason") == "stop":
                break

        content = "".join(full_text).strip()
        if not content:
            content = "(empty response from DeepSeek)"

        return JSONResponse(content=make_openai_response(content))

    except AuthenticationError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except RateLimitError as e:
        raise HTTPException(status_code=429, detail=str(e))
    except (NetworkError, APIError) as e:
        # Session might be dead → clear it so next request creates new
        session_mgr.chat_id = None
        raise HTTPException(status_code=502, detail=str(e))
    except Exception as e:
        session_mgr.chat_id = None
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")


@app.get("/")
async def root():
    return {
        "message": "DeepSeek4Free API is running (with smart session reuse)",
        "docs": "/docs",
        "health": "/health",
        "models": "/v1/models",
        "chat": "POST /v1/chat/completions",
        "session": session_mgr.status(),
    }


@app.post("/v1/session/reset")
async def reset_session():
    """Force create a new chat session"""
    if not api_client:
        raise HTTPException(status_code=503, detail="API client not ready")
    chat_id = session_mgr.force_new(api_client)
    return {"status": "ok", "new_chat_id": chat_id}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api_server:app", host="0.0.0.0", port=8001, reload=False)
