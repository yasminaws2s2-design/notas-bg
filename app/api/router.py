from fastapi import APIRouter

from app.modules.notes.router import router as notes_router

api_router = APIRouter()


@api_router.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "ok"}


api_router.include_router(notes_router, prefix="/notes", tags=["notes"])
