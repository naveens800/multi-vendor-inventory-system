"""Item-Vendor association CRUD and supplier listing."""

from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.item_vendor import ItemVendor
from app.models.vendor import Vendor
from app.schemas.item_vendor import LinkVendorRequest, SupplierInfo


class CRUDItemVendor:
    """Approve vendor for item (create link) and list suppliers."""

    async def link_vendor(
        self,
        db: AsyncSession,
        *,
        item_id: int,
        payload: LinkVendorRequest,
    ) -> ItemVendor:
        """Create an ItemVendor link (approve vendor for item) with unit_cost."""
        link = ItemVendor(
            item_id=item_id,
            vendor_id=payload.vendor_id,
            unit_cost=Decimal(str(payload.unit_cost)),
        )
        db.add(link)
        await db.flush()
        await db.refresh(link)
        return link

    async def get_link(
        self,
        db: AsyncSession,
        *,
        item_id: int,
        vendor_id: int,
    ) -> ItemVendor | None:
        """Return the ItemVendor link if it exists."""
        result = await db.execute(
            select(ItemVendor).where(
                ItemVendor.item_id == item_id,
                ItemVendor.vendor_id == vendor_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_suppliers_for_item(
        self,
        db: AsyncSession,
        *,
        item_id: int,
    ) -> list[SupplierInfo]:
        """List all approved vendors (suppliers) for an item with vendor details."""
        result = await db.execute(
            select(ItemVendor, Vendor)
            .join(Vendor, ItemVendor.vendor_id == Vendor.id)
            .where(ItemVendor.item_id == item_id)
        )
        rows = result.all()
        return [
            SupplierInfo(
                id=iv.id,
                vendor_id=iv.vendor_id,
                unit_cost=float(iv.unit_cost),
                vendor_name=v.name,
                contact_email=v.contact_email,
                is_active=v.is_active,
            )
            for iv, v in rows
        ]


item_vendor_crud = CRUDItemVendor()
