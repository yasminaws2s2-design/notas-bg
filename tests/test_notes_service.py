from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest

from app.modules.notes.schemas import NoteCreate, NoteUpdate
from app.modules.notes.service import EmptyNoteUpdate, NoteNotFound, NoteService


class FakeNoteRepository:
    def __init__(self) -> None:
        self.rows: dict[tuple[str, UUID], dict] = {}

    async def create(self, note_id: UUID, owner_id: str, title: str, body: str) -> dict:
        now = datetime.now(timezone.utc)
        row = {
            "id": note_id,
            "owner_id": owner_id,
            "title": title,
            "body": body,
            "created_at": now,
            "updated_at": now,
        }
        self.rows[(owner_id, note_id)] = row
        return row

    async def list_by_owner(self, owner_id: str) -> list[dict]:
        return [row for (owner, _), row in self.rows.items() if owner == owner_id]

    async def get_by_id(self, note_id: UUID, owner_id: str) -> dict | None:
        return self.rows.get((owner_id, note_id))

    async def update(
        self,
        note_id: UUID,
        owner_id: str,
        title: str | None,
        body: str | None,
    ) -> dict | None:
        row = self.rows.get((owner_id, note_id))
        if row is None:
            return None
        if title is not None:
            row["title"] = title
        if body is not None:
            row["body"] = body
        row["updated_at"] = datetime.now(timezone.utc)
        return row

    async def delete(self, note_id: UUID, owner_id: str) -> bool:
        return self.rows.pop((owner_id, note_id), None) is not None


@pytest.fixture
def service():
    return NoteService(FakeNoteRepository())


async def _create(service: NoteService, owner_id: str = "user-1", title: str = "Compras"):
    return await service.create_note(owner_id, NoteCreate(title=title, body="leite"))


def test_create_and_list_are_scoped_to_owner(service):
    import asyncio

    created = asyncio.run(_create(service))
    asyncio.run(_create(service, owner_id="user-2", title="Outra"))

    notes = asyncio.run(service.list_notes("user-1"))

    assert created.owner_id == "user-1"
    assert [note.id for note in notes] == [created.id]


def test_get_missing_note_raises(service):
    import asyncio

    with pytest.raises(NoteNotFound):
        asyncio.run(service.get_note("user-1", uuid4()))


def test_update_requires_a_field(service):
    import asyncio

    created = asyncio.run(_create(service))

    with pytest.raises(EmptyNoteUpdate):
        asyncio.run(service.update_note("user-1", created.id, NoteUpdate()))


def test_update_and_delete(service):
    import asyncio

    created = asyncio.run(_create(service))
    updated = asyncio.run(
        service.update_note("user-1", created.id, NoteUpdate(title="Feira"))
    )

    assert updated.title == "Feira"
    asyncio.run(service.delete_note("user-1", created.id))

    with pytest.raises(NoteNotFound):
        asyncio.run(service.get_note("user-1", created.id))
