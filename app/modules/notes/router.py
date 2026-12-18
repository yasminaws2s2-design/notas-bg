from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.core.database import get_pool
from app.modules.auth.dependencies import CurrentUser, require_roles
from app.modules.auth.roles import Role
from app.modules.notes.repository import NoteRepository
from app.modules.notes.schemas import NoteCreate, NoteRead, NoteUpdate
from app.modules.notes.service import EmptyNoteUpdate, NoteNotFound, NoteService

router = APIRouter()


def get_note_service(pool=Depends(get_pool)) -> NoteService:
    return NoteService(NoteRepository(pool))


def _map_note_error(exc: Exception) -> HTTPException:
    if isinstance(exc, NoteNotFound):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nota não encontrada")
    if isinstance(exc, EmptyNoteUpdate):
        return HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Nenhum campo para atualizar",
        )
    raise exc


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
    try:
        return await service.get_note(user.subject, note_id)
    except NoteNotFound as exc:
        raise _map_note_error(exc) from exc


@router.patch("/{note_id}", response_model=NoteRead)
async def update_note(
    note_id: UUID,
    data: NoteUpdate,
    user: CurrentUser = Depends(require_roles(Role.USER, Role.ADMIN)),
    service: NoteService = Depends(get_note_service),
) -> NoteRead:
    try:
        return await service.update_note(user.subject, note_id, data)
    except (NoteNotFound, EmptyNoteUpdate) as exc:
        raise _map_note_error(exc) from exc


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_note(
    note_id: UUID,
    user: CurrentUser = Depends(require_roles(Role.USER, Role.ADMIN)),
    service: NoteService = Depends(get_note_service),
) -> Response:
    try:
        await service.delete_note(user.subject, note_id)
    except NoteNotFound as exc:
        raise _map_note_error(exc) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
