"""Item schemas."""

from pydantic import BaseModel, ConfigDict, Field


class ItemBase(BaseModel):
    """Base item fields."""

    sku: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=256)
    description: str | None = None
    total_stock: int = Field(default=0, ge=0)


class ItemCreate(ItemBase):
    """Schema for creating an item."""

    pass


class ItemUpdate(BaseModel):
    """Schema for partial item update."""

    sku: str | None = Field(None, min_length=1, max_length=64)
    name: str | None = Field(None, min_length=1, max_length=256)
    description: str | None = None
    total_stock: int | None = Field(None, ge=0)


class ItemResponse(ItemBase):
    """Schema for item response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
