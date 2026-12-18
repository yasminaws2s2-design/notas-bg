from datetime import datetime, timezone
from uuid import UUID, uuid4

from app.modules.auth.dependencies import CurrentUser, verify_token
from app.modules.auth.roles import Role
from app.modules.notes.router import get_note_service
from app.modules.notes.service import NoteService


class InMemoryNoteRepository:
    def __init__(self) -> None:
        self.rows: dict[tuple[str, UUID], dict] = {}

    async def create(self, note_id, owner_id, title, body):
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

    async def list_by_owner(self, owner_id):
        return [row for (owner, _), row in self.rows.items() if owner == owner_id]

    async def get_by_id(self, note_id, owner_id):
        return self.rows.get((owner_id, note_id))

    async def update(self, note_id, owner_id, title, body):
        row = self.rows.get((owner_id, note_id))
        if row is None:
            return None
        if title is not None:
            row["title"] = title
        if body is not None:
            row["body"] = body
        row["updated_at"] = datetime.now(timezone.utc)
        return row

    async def delete(self, note_id, owner_id):
        return self.rows.pop((owner_id, note_id), None) is not None


def test_notes_crud(client):
    repository = InMemoryNoteRepository()
    client.app.dependency_overrides[verify_token] = lambda: CurrentUser(
        subject="user-1",
        roles=frozenset({Role.USER}),
    )
    client.app.dependency_overrides[get_note_service] = lambda: NoteService(repository)

    created = client.post("/notes", json={"title": "Compras", "body": "leite"})
    assert created.status_code == 201
    note_id = created.json()["id"]
    assert created.json()["owner_id"] == "user-1"

    listed = client.get("/notes")
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [note_id]

    fetched = client.get(f"/notes/{note_id}")
    assert fetched.status_code == 200
    assert fetched.json()["title"] == "Compras"

    updated = client.patch(f"/notes/{note_id}", json={"title": "Feira"})
    assert updated.status_code == 200
    assert updated.json()["title"] == "Feira"

    missing = client.get(f"/notes/{uuid4()}")
    assert missing.status_code == 404

    deleted = client.delete(f"/notes/{note_id}")
    assert deleted.status_code == 204
    assert client.get(f"/notes/{note_id}").status_code == 404

    client.app.dependency_overrides.clear()


def test_notes_require_a_token(client):
    response = client.get("/notes")

    assert response.status_code == 401
