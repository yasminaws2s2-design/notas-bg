import httpx
from fastapi import Request

from app.core.config import Settings


def create_http_client(settings: Settings) -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=settings.http_timeout_seconds)


async def close_http_client(client: httpx.AsyncClient) -> None:
    await client.aclose()


def get_http_client(request: Request) -> httpx.AsyncClient:
    return request.app.state.http_client
