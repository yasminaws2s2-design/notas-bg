from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.db.session import create_engine, create_session_factory, dispose_engine
from app.modules.notes.router import router as notes_router
from app.shared.exceptions import AppError, app_error_handler
from app.shared.http import close_http_client, create_http_client
from app.shared.logging import get_logger, setup_logging

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    setup_logging("DEBUG" if settings.debug else "INFO")
    app.state.engine = None
    app.state.session_factory = None
    app.state.http_client = None
    logger.info("iniciando %s (%s)", settings.app_name, settings.environment)
    try:
        app.state.engine = create_engine(settings)
        app.state.session_factory = create_session_factory(app.state.engine)
        app.state.http_client = create_http_client(settings)
        yield
    finally:
        if app.state.http_client is not None:
            await close_http_client(app.state.http_client)
        if app.state.engine is not None:
            await dispose_engine(app.state.engine)
        logger.info("encerrando %s", settings.app_name)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_exception_handler(AppError, app_error_handler)

    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(notes_router, prefix="/notes", tags=["notes"])
    return app


app = create_app()
