"""Reports CRUD: profit/cost summary from completed POs."""

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.purchase_order import PurchaseOrder, POStatus
from app.models.po_line_item import POLineItem
from app.models.vendor import Vendor
from app.schemas.reports import ProfitsReportResponse, VendorSpendSummary


async def get_profits_report(db: AsyncSession) -> ProfitsReportResponse:
    """Aggregate total spend from completed POs and per-vendor breakdown."""
    # Total spend and completed PO count
    total_subq = (
        select(
            func.coalesce(func.sum(POLineItem.quantity * POLineItem.price_at_purchase), 0).label("total"),
        )
        .select_from(POLineItem)
        .join(PurchaseOrder, POLineItem.purchase_order_id == PurchaseOrder.id)
        .where(PurchaseOrder.status == POStatus.COMPLETED)
    )
    total_result = await db.execute(total_subq)
    total_spend = float(total_result.scalar_one() or 0)

    count_result = await db.execute(
        select(func.count(PurchaseOrder.id)).where(PurchaseOrder.status == POStatus.COMPLETED)
    )
    completed_count = count_result.scalar_one() or 0

    # Per-vendor: spend from line items, PO count from purchase_orders
    spend_by_vendor = await db.execute(
        select(
            PurchaseOrder.vendor_id,
            func.sum(POLineItem.quantity * POLineItem.price_at_purchase).label("spend"),
        )
        .select_from(POLineItem)
        .join(PurchaseOrder, POLineItem.purchase_order_id == PurchaseOrder.id)
        .where(PurchaseOrder.status == POStatus.COMPLETED)
        .group_by(PurchaseOrder.vendor_id)
    )
    spend_rows = spend_by_vendor.all()

    po_count_by_vendor = await db.execute(
        select(PurchaseOrder.vendor_id, func.count(PurchaseOrder.id).label("po_count"))
        .where(PurchaseOrder.status == POStatus.COMPLETED)
        .group_by(PurchaseOrder.vendor_id)
    )
    count_map = {r.vendor_id: r.po_count for r in po_count_by_vendor.all()}

    vendor_ids = [r.vendor_id for r in spend_rows]
    vendors_map: dict[int, str] = {}
    if vendor_ids:
        v_result = await db.execute(select(Vendor.id, Vendor.name).where(Vendor.id.in_(vendor_ids)))
        vendors_map = {r.id: r.name for r in v_result.all()}

    by_vendor = [
        VendorSpendSummary(
            vendor_id=r.vendor_id,
            vendor_name=vendors_map.get(r.vendor_id, "Unknown"),
            total_spend=float(r.spend),
            completed_order_count=count_map.get(r.vendor_id, 0),
        )
        for r in spend_rows
    ]

    return ProfitsReportResponse(
        total_spend_completed_pos=total_spend,
        completed_orders_count=completed_count,
        by_vendor=by_vendor,
    )
