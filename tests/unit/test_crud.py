"""Unit tests for CRUD layer (with real async session and in-memory SQLite)."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud.item import item_crud
from app.crud.vendor import vendor_crud
from app.crud.item_vendor import item_vendor_crud
from app.crud.purchase_order import purchase_order_crud
from app.schemas.item import ItemCreate
from app.schemas.vendor import VendorCreate
from app.schemas.item_vendor import LinkVendorRequest
from app.schemas.purchase_order import PurchaseOrderCreate, POLineItemCreate
from app.models.purchase_order import POStatus


@pytest.fixture
async def sample_item(db_session: AsyncSession):
    """One item in DB."""
    payload = ItemCreate(sku="UNIT-SKU", name="Unit Item", description="For CRUD tests", total_stock=0)
    item = await item_crud.create(db_session, payload=payload)
    await db_session.flush()
    return item


@pytest.fixture
async def sample_vendor(db_session: AsyncSession):
    """One vendor in DB."""
    payload = VendorCreate(name="Unit Vendor", contact_email="vendor@test.com", is_active=True)
    vendor = await vendor_crud.create(db_session, payload=payload)
    await db_session.flush()
    return vendor


class TestItemCrud:
    """Item CRUD operations."""

    @pytest.mark.asyncio
    async def test_create_and_get(self, db_session: AsyncSession):
        payload = ItemCreate(sku="CRUD-1", name="Item One", total_stock=5)
        created = await item_crud.create(db_session, payload=payload)
        assert created.id is not None
        assert created.sku == "CRUD-1"
        assert created.total_stock == 5
        got = await item_crud.get(db_session, created.id)
        assert got is not None
        assert got.sku == created.sku

    @pytest.mark.asyncio
    async def test_get_by_sku(self, db_session: AsyncSession, sample_item):
        found = await item_crud.get_by_sku(db_session, sku="UNIT-SKU")
        assert found is not None
        assert found.id == sample_item.id

    @pytest.mark.asyncio
    async def test_increment_stock(self, db_session: AsyncSession, sample_item):
        await item_crud.increment_stock(db_session, item_id=sample_item.id, quantity=100)
        await db_session.refresh(sample_item)
        assert sample_item.total_stock == 100


class TestItemVendorCrud:
    """Item-Vendor link and suppliers."""

    @pytest.mark.asyncio
    async def test_link_vendor_and_get_suppliers(
        self, db_session: AsyncSession, sample_item, sample_vendor
    ):
        link_payload = LinkVendorRequest(vendor_id=sample_vendor.id, unit_cost=2.50)
        link = await item_vendor_crud.link_vendor(
            db_session, item_id=sample_item.id, payload=link_payload
        )
        assert link.item_id == sample_item.id
        assert link.vendor_id == sample_vendor.id
        assert float(link.unit_cost) == 2.50
        suppliers = await item_vendor_crud.get_suppliers_for_item(db_session, item_id=sample_item.id)
        assert len(suppliers) == 1
        assert suppliers[0].vendor_id == sample_vendor.id
        assert suppliers[0].vendor_name == "Unit Vendor"


class TestPurchaseOrderCrud:
    """PO create and status update (stock increment)."""

    @pytest.mark.asyncio
    async def test_create_po_requires_linked_vendor(
        self, db_session: AsyncSession, sample_item, sample_vendor
    ):
        # No link yet -> create should raise
        payload = PurchaseOrderCreate(
            vendor_id=sample_vendor.id,
            line_items=[POLineItemCreate(item_id=sample_item.id, quantity=1, price_at_purchase=1.0)],
        )
        with pytest.raises(ValueError, match="not approved"):
            await purchase_order_crud.create(db_session, payload=payload)

    @pytest.mark.asyncio
    async def test_create_po_and_complete_increments_stock(
        self, db_session: AsyncSession, sample_item, sample_vendor
    ):
        await item_vendor_crud.link_vendor(
            db_session,
            item_id=sample_item.id,
            payload=LinkVendorRequest(vendor_id=sample_vendor.id, unit_cost=1.0),
        )
        payload = PurchaseOrderCreate(
            vendor_id=sample_vendor.id,
            line_items=[
                POLineItemCreate(item_id=sample_item.id, quantity=50, price_at_purchase=2.0)
            ],
        )
        po = await purchase_order_crud.create(db_session, payload=payload)
        assert po.status == POStatus.DRAFT
        po_full = await purchase_order_crud.get_with_lines(db_session, po.id)
        assert po_full is not None
        updated = await purchase_order_crud.update_status(
            db_session, order=po_full, new_status=POStatus.COMPLETED
        )
        assert updated.status == POStatus.COMPLETED
        await db_session.refresh(sample_item)
        assert sample_item.total_stock == 50
