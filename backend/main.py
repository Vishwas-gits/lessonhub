import logging
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from backend.config import settings, validate_production_settings
from backend.database import engine, init_db

from backend.api.routes_source import router as source_router
from backend.api.routes_contract import router as contract_router
from backend.api.routes_pack import router as pack_router
from backend.api.routes_decision import router as decision_router
from backend.api.routes_student import router as student_router
from backend.api.routes_presets import router as presets_router
from backend.api.routes_question import router as question_router
from backend.api.routes_auth import router as auth_router
from backend.api.routes_teacher_analytics import router as teacher_analytics_router
from backend.api.routes_classroom import router as classroom_router

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    validate_production_settings()
    init_db()
    yield

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="LessonFoundry – Constraint-Aware Learning Asset Generation Studio (Milestone 0)",
    version="0.1.0",
    lifespan=lifespan
)

# CORS configuration
cors_origins = [
    origin.strip().rstrip("/")
    for origin in settings.CORS_ORIGINS.split(",")
    if origin.strip()
]
allowed_origins = set(cors_origins)
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def protect_cookie_authenticated_mutations(request, call_next):
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        origin = request.headers.get("origin")
        has_session_cookie = bool(request.cookies.get("lf_session"))
        creates_session = request.url.path in {
            f"{settings.API_V1_STR}/auth/login",
            f"{settings.API_V1_STR}/auth/register",
        }
        uses_cookie_auth = (
            has_session_cookie
            and not request.headers.get("authorization")
            and not creates_session
        )
        if (
            (uses_cookie_auth and origin not in allowed_origins)
            or (creates_session and origin and origin not in allowed_origins)
        ):
            return JSONResponse(
                status_code=403,
                content={"detail": "Request origin is not allowed."}
            )
    return await call_next(request)

# Include API Routers
app.include_router(source_router, prefix=settings.API_V1_STR)
app.include_router(contract_router, prefix=settings.API_V1_STR)
app.include_router(pack_router, prefix=settings.API_V1_STR)
app.include_router(decision_router, prefix=settings.API_V1_STR)
app.include_router(student_router, prefix=settings.API_V1_STR)
app.include_router(presets_router, prefix=settings.API_V1_STR)
app.include_router(question_router, prefix=settings.API_V1_STR)
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(teacher_analytics_router, prefix=settings.API_V1_STR)
app.include_router(classroom_router, prefix=settings.API_V1_STR)

from backend.config import get_effective_llm_provider, get_effective_groq_model, get_effective_gemini_model

@app.get("/health")
def healthcheck():
    active_provider = get_effective_llm_provider()
    active_model = get_effective_groq_model() if active_provider == "groq" else get_effective_gemini_model()
    return {
        "status": "ok",
        "project": settings.PROJECT_NAME,
        "provider": active_provider,
        "model_configured": active_model,
        "sqlite_wal": True
    }

@app.get("/health/live")
def liveness_check():
    return {"status": "ok"}

@app.get("/health/ready")
def readiness_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        logger.exception("Readiness check failed because the database is unavailable")
        raise HTTPException(status_code=503, detail="Database is unavailable.") from error
    return {"status": "ready", "database": "ok"}

# Mount static frontend build if present
frontend_dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/assets", StaticFiles(directory=str(frontend_dist / "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        file_path = frontend_dist / full_path
        if file_path.exists() and file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(frontend_dist / "index.html")
