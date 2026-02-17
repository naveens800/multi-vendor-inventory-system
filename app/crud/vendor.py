"""Vendor CRUD operations."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.crud.base import CRUDBase
from app.models.vendor import Vendor
from app.schemas.vendor import VendorCreate, VendorUpdate


class CRUDVendor(CRUDBase[Vendor]):
    """CRUD for Vendor with create and update."""

    async def create(self, db: AsyncSession, *, payload: VendorCreate) -> Vendor:
        """Create a new vendor."""
        vendor = Vendor(
            name=payload.name,
            contact_email=payload.contact_email,
            is_active=payload.is_active,
        )
        db.add(vendor)
        await db.flush()
        await db.refresh(vendor)
        return vendor

    async def update(
        self,
        db: AsyncSession,
        *,
        vendor: Vendor,
        payload: VendorUpdate,
    ) -> Vendor:
        """Update a vendor with partial data."""
        data = payload.model_dump(exclude_unset=True)
        for key, value in data.items():
            setattr(vendor, key, value)
        await db.flush()
        await db.refresh(vendor)
        return vendor


vendor_crud = CRUDVendor(Vendor)
