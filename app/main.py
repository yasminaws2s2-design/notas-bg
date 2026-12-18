from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.core.database import close_pool, create_pool
from app.core.http import close_http_client, create_http_client
from app.core.logging import get_logger, setup_logging
from app.modules.notes.repository import NoteRepository

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    setup_logging("DEBUG" if settings.debug else "INFO")
    app.state.db_pool = None
    app.state.http_client = None
    logger.info("iniciando %s (%s)", settings.app_name, settings.environment)
    try:
        app.state.db_pool = await create_pool(settings)
        app.state.http_client = create_http_client(settings)
        await NoteRepository(app.state.db_pool).ensure_schema()
        yield
    finally:
        if app.state.http_client is not None:
            await close_http_client(app.state.http_client)
        if app.state.db_pool is not None:
            await close_pool(app.state.db_pool)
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
    app.include_router(api_router)
    return app


app = create_app()
