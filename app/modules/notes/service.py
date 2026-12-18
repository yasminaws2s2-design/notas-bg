from collections.abc import Mapping
from uuid import UUID, uuid4

from app.modules.notes.repository import NoteRepository
from app.modules.notes.schemas import NoteCreate, NoteRead, NoteUpdate


class NoteNotFound(Exception):
    pass


class EmptyNoteUpdate(Exception):
    pass


class NoteService:
    def __init__(self, repository: NoteRepository) -> None:
        self._repository = repository

    async def create_note(self, owner_id: str, data: NoteCreate) -> NoteRead:
        row = await self._repository.create(uuid4(), owner_id, data.title, data.body)
        return _to_note(row)

    async def list_notes(self, owner_id: str) -> list[NoteRead]:
        rows = await self._repository.list_by_owner(owner_id)
        return [_to_note(row) for row in rows]

    async def get_note(self, owner_id: str, note_id: UUID) -> NoteRead:
        row = await self._repository.get_by_id(note_id, owner_id)
        if row is None:
            raise NoteNotFound()
        return _to_note(row)

    async def update_note(self, owner_id: str, note_id: UUID, data: NoteUpdate) -> NoteRead:
        if data.title is None and data.body is None:
            raise EmptyNoteUpdate()
        row = await self._repository.update(note_id, owner_id, data.title, data.body)
        if row is None:
            raise NoteNotFound()
        return _to_note(row)

    async def delete_note(self, owner_id: str, note_id: UUID) -> None:
        deleted = await self._repository.delete(note_id, owner_id)
        if not deleted:
            raise NoteNotFound()


def _to_note(row: Mapping) -> NoteRead:
    return NoteRead.model_validate(dict(row))
