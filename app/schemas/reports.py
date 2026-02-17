"""Report response schemas."""

from pydantic import BaseModel


class VendorSpendSummary(BaseModel):
    """Spend per vendor (from completed POs)."""

    vendor_id: int
    vendor_name: str
    total_spend: float
    completed_order_count: int


class ProfitsReportResponse(BaseModel):
    """Summary for profit report (costs from completed POs; no sales data in this system)."""

    total_spend_completed_pos: float
    completed_orders_count: int
    by_vendor: list[VendorSpendSummary]
