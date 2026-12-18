from uuid import UUID

import asyncpg

CREATE_NOTES = """
CREATE TABLE IF NOT EXISTS notes (
    id UUID PRIMARY KEY,
    owner_id TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
)
"""

CREATE_NOTES_OWNER_INDEX = """
CREATE INDEX IF NOT EXISTS notes_owner_id_idx ON notes (owner_id)
"""

NOTE_COLUMNS = "id, owner_id, title, body, created_at, updated_at"


class NoteRepository:
    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def ensure_schema(self) -> None:
        await self._pool.execute(CREATE_NOTES)
        await self._pool.execute(CREATE_NOTES_OWNER_INDEX)

    async def create(self, note_id: UUID, owner_id: str, title: str, body: str) -> asyncpg.Record:
        row = await self._pool.fetchrow(
            f"""
            INSERT INTO notes (id, owner_id, title, body)
            VALUES ($1, $2, $3, $4)
            RETURNING {NOTE_COLUMNS}
            """,
            note_id,
            owner_id,
            title,
            body,
        )
        if row is None:
            raise RuntimeError("Falha ao criar a nota")
        return row

    async def list_by_owner(self, owner_id: str) -> list[asyncpg.Record]:
        return await self._pool.fetch(
            f"""
            SELECT {NOTE_COLUMNS}
            FROM notes
            WHERE owner_id = $1
            ORDER BY created_at DESC
            """,
            owner_id,
        )

    async def get_by_id(self, note_id: UUID, owner_id: str) -> asyncpg.Record | None:
        return await self._pool.fetchrow(
            f"""
            SELECT {NOTE_COLUMNS}
            FROM notes
            WHERE id = $1 AND owner_id = $2
            """,
            note_id,
            owner_id,
        )

    async def update(
        self,
        note_id: UUID,
        owner_id: str,
        title: str | None,
        body: str | None,
    ) -> asyncpg.Record | None:
        return await self._pool.fetchrow(
            f"""
            UPDATE notes
            SET
                title = COALESCE($3, title),
                body = COALESCE($4, body),
                updated_at = NOW()
            WHERE id = $1 AND owner_id = $2
            RETURNING {NOTE_COLUMNS}
            """,
            note_id,
            owner_id,
            title,
            body,
        )

    async def delete(self, note_id: UUID, owner_id: str) -> bool:
        result = await self._pool.execute(
            "DELETE FROM notes WHERE id = $1 AND owner_id = $2",
            note_id,
            owner_id,
        )
        return result == "DELETE 1"
