"""Purchase order and line item schemas."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.purchase_order import POStatus


class POLineItemCreate(BaseModel):
    """Schema for a single line item when creating a PO."""

    item_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0)
    price_at_purchase: float = Field(..., gt=0)


class PurchaseOrderCreate(BaseModel):
    """Schema for creating a purchase order."""

    vendor_id: int = Field(..., gt=0)
    line_items: list[POLineItemCreate] = Field(..., min_length=1)


class PurchaseOrderUpdateStatus(BaseModel):
    """Schema for updating PO status."""

    status: POStatus


class POLineItemResponse(BaseModel):
    """Schema for PO line item response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    purchase_order_id: int
    item_id: int
    quantity: int
    price_at_purchase: Decimal | float


class PurchaseOrderResponse(BaseModel):
    """Schema for purchase order response (full, with line items)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    vendor_id: int
    status: POStatus
    created_at: datetime
    line_items: list[POLineItemResponse] = []


class PurchaseOrderSummary(BaseModel):
    """Schema for purchase order in list (no line items)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    vendor_id: int
    status: POStatus
    created_at: datetime
