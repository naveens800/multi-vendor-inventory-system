"""Integration tests: health and unauthenticated access."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_no_auth_required(client: AsyncClient):
    """Health endpoint does not require X-User-Role."""
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_api_items_list_without_role_returns_403(client: AsyncClient):
    """List items without X-User-Role returns 403."""
    r = await client.get("/api/items/")
    assert r.status_code == 403
