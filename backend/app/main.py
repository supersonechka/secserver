import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, SessionLocal, engine, get_db
from app.db_migrate import (
    migrate_email_verification,
    migrate_employees,
    migrate_pass_multi_checkpoints,
)
from app.routers import access_events, auth, employees, incidents, passes, security_objects
from app.security import InputValidationError
from app.seed import run_seed

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    migrate_pass_multi_checkpoints(engine)
    migrate_employees(engine)
    migrate_email_verification(engine)
    db = SessionLocal()
    try:
        run_seed(db)
    finally:
        db.close()
    yield


_is_production = settings.environment.lower() == "production"

app = FastAPI(
    title="Физическая безопасность API",
    description="REST API: физическая безопасность и пропускной режим (ЛР4)",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None if _is_production else "/docs",
    redoc_url=None if _is_production else "/redoc",
    openapi_url=None if _is_production else "/openapi.json",
)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _json_safe_validation_errors(exc: RequestValidationError) -> list[dict]:
    """Pydantic кладёт объекты исключений в ctx — их нельзя сериализовать в JSON."""
    safe: list[dict] = []
    for err in exc.errors():
        item: dict = {
            "type": err.get("type"),
            "loc": err.get("loc"),
            "msg": err.get("msg"),
        }
        if "input" in err:
            item["input"] = err["input"]
        safe.append(item)
    return safe


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Ошибка валидации данных",
            "errors": _json_safe_validation_errors(exc),
        },
    )


@app.exception_handler(InputValidationError)
async def input_validation_handler(_request: Request, exc: InputValidationError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.exception_handler(Exception)
async def generic_exception_handler(_request: Request, exc: Exception):
    logger.exception("Unhandled error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Внутренняя ошибка сервера"},
    )


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        logger.exception("Health check failed: %s", exc)
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "status": "ok",
        "service": "physsec-api",
        "environment": settings.environment,
        "database": "ok",
    }


app.include_router(auth.router)
app.include_router(employees.router)
app.include_router(security_objects.router)
app.include_router(incidents.router)
app.include_router(passes.router)
app.include_router(access_events.router)
