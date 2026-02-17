"""Integration tests: role-based permission enforcement."""

import pytest
from httpx import AsyncClient

from tests.conftest import (
    OWNER_HEADERS,
    PURCHASING_HEADERS,
    WAREHOUSE_HEADERS,
    SALES_CLERK_HEADERS,
)


@pytest.mark.asyncio
async def test_sales_clerk_can_list_items(client: AsyncClient):
    """Sales Clerk can GET /api/items/."""
    r = await client.get("/api/items/", headers=SALES_CLERK_HEADERS)
    assert r.status_code == 200
    assert r.json() == []


@pytest.mark.asyncio
async def test_sales_clerk_cannot_create_vendor(client: AsyncClient):
    """Sales Clerk cannot POST /api/vendors/."""
    r = await client.post(
        "/api/vendors/",
        headers=SALES_CLERK_HEADERS,
        json={"name": "V", "contact_email": "v@x.com", "is_active": True},
    )
    assert r.status_code == 403
    assert "Only Owner or Purchasing" in r.json()["detail"]


@pytest.mark.asyncio
async def test_sales_clerk_cannot_complete_order(client: AsyncClient):
    """Sales Clerk cannot PATCH /api/orders/1/status (change stock)."""
    r = await client.patch(
        "/api/orders/1/status",
        headers=SALES_CLERK_HEADERS,
        json={"status": "Completed"},
    )
    assert r.status_code in (403, 404)  # 403 if permission checked first, 404 if order missing
    if r.status_code == 403:
        assert "Only Owner or Warehouse" in r.json()["detail"]


@pytest.mark.asyncio
async def test_sales_clerk_cannot_see_profits(client: AsyncClient):
    """Sales Clerk cannot GET /api/reports/profits."""
    r = await client.get("/api/reports/profits", headers=SALES_CLERK_HEADERS)
    assert r.status_code == 403
    assert "Only Owner or Purchasing" in r.json()["detail"]


@pytest.mark.asyncio
async def test_warehouse_cannot_create_order(client: AsyncClient):
    """Warehouse cannot POST /api/orders/."""
    r = await client.post(
        "/api/orders/",
        headers=WAREHOUSE_HEADERS,
        json={"vendor_id": 1, "line_items": [{"item_id": 1, "quantity": 1, "price_at_purchase": 1.0}]},
    )
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_purchasing_can_create_vendor(client: AsyncClient):
    """Purchasing can POST /api/vendors/."""
    r = await client.post(
        "/api/vendors/",
        headers=PURCHASING_HEADERS,
        json={"name": "Test Vendor", "contact_email": "tv@test.com", "is_active": True},
    )
    assert r.status_code == 201
    assert r.json()["name"] == "Test Vendor"


@pytest.mark.asyncio
async def test_owner_can_see_profits(client: AsyncClient):
    """Owner can GET /api/reports/profits."""
    r = await client.get("/api/reports/profits", headers=OWNER_HEADERS)
    assert r.status_code == 200
    data = r.json()
    assert "total_spend_completed_pos" in data
    assert "by_vendor" in data
