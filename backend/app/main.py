from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_admin import router as admin_router
from app.api.routes_auth import router as auth_router
from app.api.routes_chat import router as chat_router
from app.api.routes_documents import router as documents_router
from app.api.routes_embeddings import router as embeddings_router
from app.api.routes_feedback import router as feedback_router
from app.api.routes_health import router as health_router
from app.api.routes_retrieval import router as retrieval_router
from app.api.routes_search import router as search_router
from app.config import get_settings


settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Reserved for future startup checks such as migrations or index readiness.
    _ = settings
    yield


app = FastAPI(
    title="Insurance AI Assistant Backend",
    version="0.1.0",
    description="Backend foundation for an internal Kazakhstan insurance legal assistant.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(documents_router)
app.include_router(search_router)
app.include_router(embeddings_router)
app.include_router(retrieval_router)
app.include_router(chat_router)
app.include_router(feedback_router)
app.include_router(admin_router)