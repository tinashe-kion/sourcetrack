from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  (registers the tables)
from .ai.client import has_api_key
from .config import settings
from .database import Base, engine
from .routers import auth, briefs, documents, query, research, summary, tasks


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="SourceTrack API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(query.router)
app.include_router(summary.router)
app.include_router(research.router)
app.include_router(tasks.router)
app.include_router(briefs.router)


@app.get("/health")
def health():
    return {"status": "ok", "ai_ready": has_api_key()}