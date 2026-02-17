"""Item-Vendor link schemas."""

from pydantic import BaseModel, ConfigDict, Field


class LinkVendorRequest(BaseModel):
    """Request to approve a vendor for an item (create ItemVendor link)."""

    vendor_id: int = Field(..., gt=0)
    unit_cost: float = Field(..., gt=0)


class ItemVendorResponse(BaseModel):
    """Response for an item-vendor association."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    item_id: int
    vendor_id: int
    unit_cost: float


class SupplierInfo(BaseModel):
    """Approved vendor info for an item (supplier list)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    vendor_id: int
    unit_cost: float
    vendor_name: str
    contact_email: str
    is_active: bool
