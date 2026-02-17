"""Integration tests: items and vendors API (CRUD, link-vendor, suppliers)."""

import pytest
from httpx import AsyncClient

from tests.conftest import OWNER_HEADERS, PURCHASING_HEADERS


@pytest.mark.asyncio
async def test_create_item(client: AsyncClient):
    """Owner can create item; duplicate SKU returns 400."""
    r = await client.post(
        "/api/items/",
        headers=OWNER_HEADERS,
        json={"sku": "INT-SKU-1", "name": "Integration Item", "description": "Test", "total_stock": 0},
    )
    assert r.status_code == 201
    data = r.json()
    assert data["sku"] == "INT-SKU-1"
    assert data["id"] is not None
    assert data["total_stock"] == 0

    r2 = await client.post(
        "/api/items/",
        headers=OWNER_HEADERS,
        json={"sku": "INT-SKU-1", "name": "Other", "total_stock": 0},
    )
    assert r2.status_code == 400
    assert "already exists" in r2.json()["detail"]


@pytest.mark.asyncio
async def test_list_and_get_item(client: AsyncClient):
    """List items and get by id."""
    await client.post(
        "/api/items/",
        headers=OWNER_HEADERS,
        json={"sku": "LIST-SKU", "name": "List Item", "total_stock": 0},
    )
    r = await client.get("/api/items/", headers=OWNER_HEADERS)
    assert r.status_code == 200
    items = r.json()
    assert len(items) >= 1
    found = next(i for i in items if i["sku"] == "LIST-SKU")
    r2 = await client.get(f"/api/items/{found['id']}", headers=OWNER_HEADERS)
    assert r2.status_code == 200
    assert r2.json()["sku"] == "LIST-SKU"


@pytest.mark.asyncio
async def test_create_vendor_and_link_to_item(client: AsyncClient):
    """Create vendor, create item, link vendor to item, get suppliers."""
    vr = await client.post(
        "/api/vendors/",
        headers=PURCHASING_HEADERS,
        json={"name": "Link Vendor", "contact_email": "link@test.com", "is_active": True},
    )
    assert vr.status_code == 201
    vendor_id = vr.json()["id"]

    ir = await client.post(
        "/api/items/",
        headers=PURCHASING_HEADERS,
        json={"sku": "LINK-ITEM", "name": "Link Item", "total_stock": 0},
    )
    assert ir.status_code == 201
    item_id = ir.json()["id"]

    link_r = await client.post(
        f"/api/items/{item_id}/link-vendor/",
        headers=PURCHASING_HEADERS,
        json={"vendor_id": vendor_id, "unit_cost": 1.25},
    )
    assert link_r.status_code == 201
    assert link_r.json()["unit_cost"] == 1.25

    sup_r = await client.get(f"/api/items/{item_id}/suppliers", headers=OWNER_HEADERS)
    assert sup_r.status_code == 200
    suppliers = sup_r.json()
    assert len(suppliers) == 1
    assert suppliers[0]["vendor_name"] == "Link Vendor"
    assert suppliers[0]["unit_cost"] == 1.25
