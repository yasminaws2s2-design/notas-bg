from uuid import UUID

from fastapi import APIRouter, Depends, Response, status

from app.core.security import CurrentUser, Role, require_roles
from app.modules.notes.repository import NoteRepository
from app.modules.notes.schemas import NoteCreate, NoteRead, NoteUpdate
from app.modules.notes.service import NoteService
from app.shared.dependencies import get_session

router = APIRouter()


def get_note_service(session=Depends(get_session)) -> NoteService:
    return NoteService(NoteRepository(session))


@router.get("", response_model=list[NoteRead])
async def list_notes(
    user: CurrentUser = Depends(require_roles(Role.USER, Role.ADMIN)),
    service: NoteService = Depends(get_note_service),
) -> list[NoteRead]:
    return await service.list_notes(user.subject)


@router.post("", response_model=NoteRead, status_code=status.HTTP_201_CREATED)
async def create_note(
    data: NoteCreate,
    user: CurrentUser = Depends(require_roles(Role.USER, Role.ADMIN)),
    service: NoteService = Depends(get_note_service),
) -> NoteRead:
    return await service.create_note(user.subject, data)


@router.get("/{note_id}", response_model=NoteRead)
async def get_note(
    note_id: UUID,
    user: CurrentUser = Depends(require_roles(Role.USER, Role.ADMIN)),
    service: NoteService = Depends(get_note_service),
) -> NoteRead:
    return await service.get_note(user.subject, note_id)


@router.patch("/{note_id}", response_model=NoteRead)
async def update_note(
    note_id: UUID,
    data: NoteUpdate,
    user: CurrentUser = Depends(require_roles(Role.USER, Role.ADMIN)),
    service: NoteService = Depends(get_note_service),
) -> NoteRead:
    return await service.update_note(user.subject, note_id, data)


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_note(
    note_id: UUID,
    user: CurrentUser = Depends(require_roles(Role.USER, Role.ADMIN)),
    service: NoteService = Depends(get_note_service),
) -> Response:
    await service.delete_note(user.subject, note_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
