"""Vendor schemas."""

from pydantic import BaseModel, ConfigDict, Field
from pydantic import EmailStr


class VendorBase(BaseModel):
    """Base vendor fields."""

    name: str = Field(..., min_length=1, max_length=256)
    contact_email: EmailStr
    is_active: bool = True


class VendorCreate(VendorBase):
    """Schema for creating a vendor."""

    pass


class VendorUpdate(BaseModel):
    """Schema for partial vendor update."""

    name: str | None = Field(None, min_length=1, max_length=256)
    contact_email: EmailStr | None = None
    is_active: bool | None = None


class VendorResponse(VendorBase):
    """Schema for vendor response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
