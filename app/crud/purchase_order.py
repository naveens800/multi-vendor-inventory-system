"""Purchase order CRUD with status transition and stock update logic."""

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.purchase_order import PurchaseOrder, POStatus
from app.models.po_line_item import POLineItem
from app.models.item_vendor import ItemVendor
from app.schemas.purchase_order import PurchaseOrderCreate, POLineItemCreate
from app.crud.item import item_crud
from app.crud.vendor import vendor_crud
from app.crud.item_vendor import item_vendor_crud


class CRUDPurchaseOrder:
    """Create PO with vendor-item validation; update status and apply stock logic."""

    async def get_with_lines(self, db: AsyncSession, order_id: int) -> PurchaseOrder | None:
        """Fetch a purchase order with its line items."""
        result = await db.execute(
            select(PurchaseOrder)
            .where(PurchaseOrder.id == order_id)
            .options(selectinload(PurchaseOrder.line_items))
        )
        return result.scalar_one_or_none()

    async def create(
        self,
        db: AsyncSession,
        *,
        payload: PurchaseOrderCreate,
    ) -> PurchaseOrder:
        """
        Create a purchase order.
        Validates that each line item's item_id is linked to the PO's vendor_id.
        """
        vendor_id = payload.vendor_id
        vendor = await vendor_crud.get(db, vendor_id)
        if not vendor:
            raise ValueError(f"Vendor id={vendor_id} not found.")
        for line in payload.line_items:
            item = await item_crud.get(db, line.item_id)
            if not item:
                raise ValueError(f"Item id={line.item_id} not found.")
            link = await item_vendor_crud.get_link(
                db, item_id=line.item_id, vendor_id=vendor_id
            )
            if link is None:
                raise ValueError(
                    f"Item id={line.item_id} is not approved for vendor id={vendor_id}. "
                    "Link the item to the vendor first via POST /items/{item_id}/link-vendor/."
                )
        po = PurchaseOrder(vendor_id=vendor_id, status=POStatus.DRAFT)
        db.add(po)
        await db.flush()
        for line in payload.line_items:
            line_item = POLineItem(
                purchase_order_id=po.id,
                item_id=line.item_id,
                quantity=line.quantity,
                price_at_purchase=line.price_at_purchase,
            )
            db.add(line_item)
        await db.flush()
        # Reload PO with line_items for response
        result = await db.execute(
            select(PurchaseOrder)
            .where(PurchaseOrder.id == po.id)
            .options(selectinload(PurchaseOrder.line_items))
        )
        return result.scalar_one()

    async def update_status(
        self,
        db: AsyncSession,
        *,
        order: PurchaseOrder,
        new_status: POStatus,
    ) -> PurchaseOrder:
        """
        Update PO status. When transitioning to Completed, increment total_stock
        for each item by line item quantity.
        """
        old_status = order.status
        order.status = new_status
        await db.flush()
        if old_status != POStatus.COMPLETED and new_status == POStatus.COMPLETED:
            await self._apply_stock_increment(db, order_id=order.id)
        await db.refresh(order)
        return order

    async def _apply_stock_increment(
        self,
        db: AsyncSession,
        *,
        order_id: int,
    ) -> None:
        """For a completed PO, add each line item's quantity to the item's total_stock."""
        result = await db.execute(
            select(POLineItem).where(POLineItem.purchase_order_id == order_id)
        )
        line_items = result.scalars().all()
        for line in line_items:
            await item_crud.increment_stock(
                db, item_id=line.item_id, quantity=line.quantity
            )

    async def get_many(
        self,
        db: AsyncSession,
        *,
        skip: int = 0,
        limit: int = 100,
    ) -> list[PurchaseOrder]:
        """List purchase orders (headers only, no line items)."""
        result = await db.execute(
            select(PurchaseOrder).offset(skip).limit(limit).order_by(PurchaseOrder.id)
        )
        return list(result.scalars().all())


purchase_order_crud = CRUDPurchaseOrder()
