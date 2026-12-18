from collections.abc import Mapping
from uuid import UUID, uuid4

from app.modules.notes.models import Note
from app.modules.notes.repository import NoteRepository
from app.modules.notes.schemas import NoteCreate, NoteRead, NoteUpdate
from app.shared.exceptions import AppError


class NoteNotFound(AppError):
    status_code = 404
    detail = "Nota não encontrada"


class EmptyNoteUpdate(AppError):
    status_code = 422
    detail = "Nenhum campo para atualizar"


class NoteService:
    def __init__(self, repository: NoteRepository) -> None:
        self._repository = repository

    async def create_note(self, owner_id: str, data: NoteCreate) -> NoteRead:
        note = await self._repository.create(uuid4(), owner_id, data.title, data.body)
        return _to_note(note)

    async def list_notes(self, owner_id: str) -> list[NoteRead]:
        notes = await self._repository.list_by_owner(owner_id)
        return [_to_note(note) for note in notes]

    async def get_note(self, owner_id: str, note_id: UUID) -> NoteRead:
        note = await self._repository.get_by_id(note_id, owner_id)
        if note is None:
            raise NoteNotFound()
        return _to_note(note)

    async def update_note(self, owner_id: str, note_id: UUID, data: NoteUpdate) -> NoteRead:
        if data.title is None and data.body is None:
            raise EmptyNoteUpdate()
        note = await self._repository.update(note_id, owner_id, data.title, data.body)
        if note is None:
            raise NoteNotFound()
        return _to_note(note)

    async def delete_note(self, owner_id: str, note_id: UUID) -> None:
        deleted = await self._repository.delete(note_id, owner_id)
        if not deleted:
            raise NoteNotFound()


def _to_note(note: Note | Mapping) -> NoteRead:
    return NoteRead.model_validate(note)
