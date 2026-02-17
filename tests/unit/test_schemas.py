"""Unit tests for Pydantic schemas (validation and serialization)."""

import pytest
from pydantic import ValidationError

from app.schemas.item import ItemCreate, ItemUpdate, ItemResponse
from app.schemas.vendor import VendorCreate, VendorUpdate
from app.schemas.item_vendor import LinkVendorRequest
from app.schemas.purchase_order import (
    POLineItemCreate,
    PurchaseOrderCreate,
    PurchaseOrderUpdateStatus,
)
from app.models.purchase_order import POStatus


class TestItemSchemas:
    """Item create/update/response validation."""

    def test_item_create_valid(self):
        data = {"sku": "SKU-001", "name": "Widget", "description": "A widget", "total_stock": 10}
        obj = ItemCreate(**data)
        assert obj.sku == "SKU-001"
        assert obj.total_stock == 10

    def test_item_create_default_stock(self):
        obj = ItemCreate(sku="X", name="Y")
        assert obj.total_stock == 0
        assert obj.description is None

    def test_item_create_sku_required(self):
        with pytest.raises(ValidationError):
            ItemCreate(name="X")  # missing sku

    def test_item_create_total_stock_non_negative(self):
        with pytest.raises(ValidationError):
            ItemCreate(sku="X", name="Y", total_stock=-1)

    def test_item_update_partial(self):
        obj = ItemUpdate(name="New Name")
        assert obj.name == "New Name"
        assert obj.sku is None
        assert obj.total_stock is None

    def test_item_response_from_attributes(self):
        class MockItem:
            id = 1
            sku = "S"
            name = "N"
            description = None
            total_stock = 5
        resp = ItemResponse.model_validate(MockItem())
        assert resp.id == 1
        assert resp.sku == "S"
        assert resp.total_stock == 5


class TestVendorSchemas:
    """Vendor create/update validation."""

    def test_vendor_create_valid(self):
        obj = VendorCreate(name="Acme", contact_email="acme@example.com", is_active=True)
        assert obj.name == "Acme"
        assert obj.contact_email == "acme@example.com"

    def test_vendor_create_invalid_email(self):
        with pytest.raises(ValidationError):
            VendorCreate(name="Acme", contact_email="not-an-email")


class TestItemVendorSchemas:
    """Link vendor request validation."""

    def test_link_vendor_valid(self):
        obj = LinkVendorRequest(vendor_id=1, unit_cost=9.99)
        assert obj.vendor_id == 1
        assert obj.unit_cost == 9.99

    def test_link_vendor_vendor_id_positive(self):
        with pytest.raises(ValidationError):
            LinkVendorRequest(vendor_id=0, unit_cost=1.0)

    def test_link_vendor_unit_cost_positive(self):
        with pytest.raises(ValidationError):
            LinkVendorRequest(vendor_id=1, unit_cost=0)


class TestPurchaseOrderSchemas:
    """PO and line item schema validation."""

    def test_po_line_item_create_valid(self):
        obj = POLineItemCreate(item_id=1, quantity=10, price_at_purchase=2.5)
        assert obj.quantity == 10

    def test_po_line_item_quantity_positive(self):
        with pytest.raises(ValidationError):
            POLineItemCreate(item_id=1, quantity=0, price_at_purchase=1.0)

    def test_purchase_order_create_valid(self):
        obj = PurchaseOrderCreate(
            vendor_id=1,
            line_items=[POLineItemCreate(item_id=1, quantity=2, price_at_purchase=1.5)],
        )
        assert obj.vendor_id == 1
        assert len(obj.line_items) == 1

    def test_purchase_order_create_line_items_non_empty(self):
        with pytest.raises(ValidationError):
            PurchaseOrderCreate(vendor_id=1, line_items=[])

    def test_purchase_order_update_status_valid(self):
        obj = PurchaseOrderUpdateStatus(status=POStatus.COMPLETED)
        assert obj.status == POStatus.COMPLETED
