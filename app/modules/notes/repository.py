from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notes.models import Note


class NoteRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, note_id: UUID, owner_id: str, title: str, body: str) -> Note:
        note = Note(id=note_id, owner_id=owner_id, title=title, body=body)
        self._session.add(note)
        await self._session.commit()
        await self._session.refresh(note)
        return note

    async def list_by_owner(self, owner_id: str) -> list[Note]:
        result = await self._session.scalars(
            select(Note).where(Note.owner_id == owner_id).order_by(Note.created_at.desc())
        )
        return list(result.all())

    async def get_by_id(self, note_id: UUID, owner_id: str) -> Note | None:
        result = await self._session.scalars(
            select(Note).where(Note.id == note_id, Note.owner_id == owner_id)
        )
        return result.one_or_none()

    async def update(
        self,
        note_id: UUID,
        owner_id: str,
        title: str | None,
        body: str | None,
    ) -> Note | None:
        note = await self.get_by_id(note_id, owner_id)
        if note is None:
            return None
        if title is not None:
            note.title = title
        if body is not None:
            note.body = body
        note.updated_at = datetime.now(timezone.utc)
        await self._session.commit()
        await self._session.refresh(note)
        return note

    async def delete(self, note_id: UUID, owner_id: str) -> bool:
        note = await self.get_by_id(note_id, owner_id)
        if note is None:
            return False
        await self._session.delete(note)
        await self._session.commit()
        return True
