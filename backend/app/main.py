from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.agents import router as agents_router
from app.api.office import router as office_router
from app.api.stats import router as stats_router
from app.api.tools import router as tools_router
from app.api.ws import router as ws_router
from app.config import settings
from app.db.database import engine
from app.db.models import Base
from app.db.redis import redis_state

STATIC_DIR = Path(__file__).resolve().parents[2] / "frontend" / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await redis_state.connect()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown
    await redis_state.disconnect()


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agents_router)
app.include_router(stats_router)
app.include_router(tools_router)
app.include_router(ws_router)
app.include_router(office_router)


@app.get("/api/health")
async def health():
    return {"status": "ok"}


# --- Static file serving for Star-Office-UI frontend ---

if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


    @app.get("/")
    async def serve_office():
        return FileResponse(str(STATIC_DIR / "index.html"))

    @app.get("/kanban")
    async def serve_kanban():
        return FileResponse(str(STATIC_DIR / "kanban.html"))
