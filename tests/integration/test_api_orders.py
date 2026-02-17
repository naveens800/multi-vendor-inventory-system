"""Integration tests: purchase orders and stock-on-complete flow."""

import pytest
from httpx import AsyncClient

from tests.conftest import OWNER_HEADERS, PURCHASING_HEADERS, WAREHOUSE_HEADERS


@pytest.mark.asyncio
async def test_create_order_without_link_returns_400(client: AsyncClient):
    """Creating a PO for item-vendor pair that is not linked returns 400."""
    # Create item and vendor but do NOT link them
    ir = await client.post(
        "/api/items/",
        headers=PURCHASING_HEADERS,
        json={"sku": "NO-LINK-SKU", "name": "No Link", "total_stock": 0},
    )
    item_id = ir.json()["id"]
    vr = await client.post(
        "/api/vendors/",
        headers=PURCHASING_HEADERS,
        json={"name": "No Link Vendor", "contact_email": "nolink@test.com", "is_active": True},
    )
    vendor_id = vr.json()["id"]

    r = await client.post(
        "/api/orders/",
        headers=PURCHASING_HEADERS,
        json={
            "vendor_id": vendor_id,
            "line_items": [
                {"item_id": item_id, "quantity": 10, "price_at_purchase": 2.0}
            ],
        },
    )
    assert r.status_code == 400
    assert "not approved" in r.json()["detail"]


@pytest.mark.asyncio
async def test_full_po_flow_and_stock_increment(client: AsyncClient):
    """Create item, vendor, link, create PO, complete PO → stock increases."""
    # Create vendor and item
    vr = await client.post(
        "/api/vendors/",
        headers=PURCHASING_HEADERS,
        json={"name": "PO Vendor", "contact_email": "po@test.com", "is_active": True},
    )
    vendor_id = vr.json()["id"]
    ir = await client.post(
        "/api/items/",
        headers=PURCHASING_HEADERS,
        json={"sku": "PO-ITEM-1", "name": "PO Item", "total_stock": 0},
    )
    item_id = ir.json()["id"]
    # Link
    await client.post(
        f"/api/items/{item_id}/link-vendor/",
        headers=PURCHASING_HEADERS,
        json={"vendor_id": vendor_id, "unit_cost": 1.0},
    )
    # Create PO
    order_r = await client.post(
        "/api/orders/",
        headers=PURCHASING_HEADERS,
        json={
            "vendor_id": vendor_id,
            "line_items": [
                {"item_id": item_id, "quantity": 30, "price_at_purchase": 1.5}
            ],
        },
    )
    assert order_r.status_code == 201
    order_id = order_r.json()["id"]
    assert order_r.json()["status"] == "Draft"
    assert len(order_r.json()["line_items"]) == 1

    # Warehouse completes the order (stock should increase)
    status_r = await client.patch(
        f"/api/orders/{order_id}/status",
        headers=WAREHOUSE_HEADERS,
        json={"status": "Completed"},
    )
    assert status_r.status_code == 200
    assert status_r.json()["status"] == "Completed"

    # Item total_stock should be 30
    item_r = await client.get(f"/api/items/{item_id}", headers=OWNER_HEADERS)
    assert item_r.status_code == 200
    assert item_r.json()["total_stock"] == 30


@pytest.mark.asyncio
async def test_list_orders_and_get_order(client: AsyncClient):
    """List orders returns summary; GET by id returns full with line_items."""
    list_r = await client.get("/api/orders/", headers=OWNER_HEADERS)
    assert list_r.status_code == 200
    orders = list_r.json()
    if orders:
        o = orders[0]
        assert "id" in o
        assert "vendor_id" in o
        assert "status" in o
        get_r = await client.get(f"/api/orders/{o['id']}", headers=OWNER_HEADERS)
        assert get_r.status_code == 200
        assert "line_items" in get_r.json()
